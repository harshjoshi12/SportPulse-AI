import os
import json
import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier
from sklearn.metrics import mean_absolute_error, root_mean_squared_error, accuracy_score, f1_score
from sqlalchemy.orm import Session

from app.models.sport import Player, PlayerMatchStat, Team, ModelMetric

MODELS_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "trained_models"))
os.makedirs(MODELS_DIR, exist_ok=True)
PLAYER_MODEL_PATH = os.path.join(MODELS_DIR, "player_performance_rf.joblib")


def _build_player_features(db: Session) -> pd.DataFrame:
    stats = db.query(PlayerMatchStat).order_by(PlayerMatchStat.match_id.asc()).all()
    players = {p.id: p for p in db.query(Player).all()}
    teams = {t.id: t for t in db.query(Team).all()}

    rows = []
    for s in stats:
        pl = players.get(s.player_id)
        opp = teams.get(s.opponent_team_id)
        if not pl or not opp:
            continue
        format_code = {"T20": 0, "ODI": 1, "Test": 2}.get(s.match_format, 0)
        rows.append({
            "batting_avg": pl.batting_avg,
            "strike_rate": pl.strike_rate,
            "recent_form_score": pl.recent_form_score,
            "consistency_score": pl.consistency_score,
            "opp_bowling_strength": opp.bowling_strength,
            "opp_batting_strength": opp.batting_strength,
            "format_code": format_code,
            "batting_position": s.batting_position,
            "overs_bowled": s.overs_bowled,
            "target_runs": s.runs_scored,
            "target_wickets": s.wickets_taken,
            "target_category": s.performance_category or "Medium",
        })
    return pd.DataFrame(rows)


def train_player_models(db: Session) -> dict:
    df = _build_player_features(db)
    feature_cols = [
        "batting_avg", "strike_rate", "recent_form_score", "consistency_score",
        "opp_bowling_strength", "opp_batting_strength", "format_code", "batting_position",
    ]

    split_idx = int(len(df) * 0.8)
    train_df = df.iloc[:split_idx]
    test_df = df.iloc[split_idx:]

    X_train, X_test = train_df[feature_cols], test_df[feature_cols]

    # 1. Runs Regressor
    runs_reg = RandomForestRegressor(n_estimators=100, max_depth=8, random_state=42, n_jobs=-1)
    runs_reg.fit(X_train, train_df["target_runs"])
    runs_pred = runs_reg.predict(X_test)
    runs_mae = round(float(mean_absolute_error(test_df["target_runs"], runs_pred)), 2)
    runs_rmse = round(float(root_mean_squared_error(test_df["target_runs"], runs_pred)), 2)

    # 2. Performance Category Classifier
    cat_clf = RandomForestClassifier(n_estimators=100, max_depth=8, random_state=42, n_jobs=-1)
    cat_clf.fit(X_train, train_df["target_category"])
    cat_pred = cat_clf.predict(X_test)
    cat_acc = round(float(accuracy_score(test_df["target_category"], cat_pred)), 4)
    cat_f1 = round(float(f1_score(test_df["target_category"], cat_pred, average="weighted", zero_division=0)), 4)

    # 3. Wickets Regressor (for bowlers/all-rounders)
    bowl_train = train_df[train_df["overs_bowled"] > 0]
    bowl_test = test_df[test_df["overs_bowled"] > 0]
    wkts_reg = RandomForestRegressor(n_estimators=80, max_depth=6, random_state=42, n_jobs=-1)
    wkts_reg.fit(bowl_train[feature_cols], bowl_train["target_wickets"])
    wkts_pred = wkts_reg.predict(bowl_test[feature_cols]) if len(bowl_test) > 0 else np.array([])
    wkts_mae = round(float(mean_absolute_error(bowl_test["target_wickets"], wkts_pred)), 2) if len(bowl_test) > 0 else 0.0

    metrics = {
        "runs_mae": runs_mae,
        "runs_rmse": runs_rmse,
        "category_accuracy": cat_acc,
        "category_f1": cat_f1,
        "wickets_mae": wkts_mae,
        "train_samples": int(len(X_train)),
        "test_samples": int(len(X_test)),
    }

    joblib.dump({
        "runs_reg": runs_reg,
        "cat_clf": cat_clf,
        "wkts_reg": wkts_reg,
        "features": feature_cols,
        "metrics": metrics,
    }, PLAYER_MODEL_PATH)

    existing = db.query(ModelMetric).filter(ModelMetric.model_name == "player_performance_prediction").first()
    if existing:
        existing.algorithm = "Random Forest (Regressor + Classifier)"
        existing.metrics_json = json.dumps(metrics)
    else:
        db.add(ModelMetric(
            model_name="player_performance_prediction",
            algorithm="Random Forest (Regressor + Classifier)",
            task_type="regression_classification",
            metrics_json=json.dumps(metrics),
        ))
    db.commit()
    return metrics


def predict_player_performance(db: Session, player_id: int, opponent_team_id: int, venue: str, match_format: str, batting_position: int) -> dict:
    if not os.path.exists(PLAYER_MODEL_PATH):
        train_player_models(db)

    bundle = joblib.load(PLAYER_MODEL_PATH)
    player = db.query(Player).filter(Player.id == player_id).first()
    opp = db.query(Team).filter(Team.id == opponent_team_id).first()
    if not player or not opp:
        raise ValueError("Invalid player or opponent team ID.")

    format_code = {"T20": 0, "ODI": 1, "Test": 2}.get(match_format, 0)
    X_in = pd.DataFrame([{
        "batting_avg": player.batting_avg,
        "strike_rate": player.strike_rate,
        "recent_form_score": player.recent_form_score,
        "consistency_score": player.consistency_score,
        "opp_bowling_strength": opp.bowling_strength,
        "opp_batting_strength": opp.batting_strength,
        "format_code": format_code,
        "batting_position": batting_position,
    }])[bundle["features"]]

    expected_runs = round(float(max(0.0, bundle["runs_reg"].predict(X_in)[0])), 1)
    expected_cat = str(bundle["cat_clf"].predict(X_in)[0])
    expected_wickets = None
    if player.role in ("Bowler", "All-Rounder") or player.total_wickets > 5:
        expected_wickets = round(float(max(0.0, bundle["wkts_reg"].predict(X_in)[0])), 1)

    return {
        "player": {
            "id": player.id,
            "name": player.name,
            "role": player.role,
            "historical_avg": player.batting_avg,
            "historical_sr": player.strike_rate,
            "recent_form_score": player.recent_form_score,
        },
        "conditions": {
            "opponent": opp.name,
            "venue": venue,
            "match_format": match_format,
            "batting_position": batting_position,
        },
        "prediction": {
            "expected_runs": expected_runs,
            "expected_wickets": expected_wickets,
            "expected_category": expected_cat,
        },
        "disclaimer": "Predicted values are statistical estimates from Random Forest models and not guaranteed match outcomes.",
        "model_metrics": bundle["metrics"],
    }
