import os
import json
import joblib
import numpy as np
import pandas as pd
from xgboost import XGBClassifier
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, roc_auc_score, confusion_matrix
from sqlalchemy.orm import Session

from app.models.sport import Match, Team, ModelMetric

MODELS_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "trained_models"))
os.makedirs(MODELS_DIR, exist_ok=True)
MATCH_MODEL_PATH = os.path.join(MODELS_DIR, "match_outcome_xgb.joblib")


def _build_match_features(db: Session) -> pd.DataFrame:
    matches = db.query(Match).order_by(Match.match_date.asc()).all()
    teams = {t.id: t for t in db.query(Team).all()}

    rows = []
    # Track chronological head-to-head and recent form
    h2h_wins = {}
    recent_results = {tid: [] for tid in teams}

    for m in matches:
        t1 = teams.get(m.team1_id)
        t2 = teams.get(m.team2_id)
        if not t1 or not t2 or not m.winner_id:
            continue

        pair = tuple(sorted([t1.id, t2.id]))
        t1_h2h = h2h_wins.get((pair, t1.id), 0)
        t2_h2h = h2h_wins.get((pair, t2.id), 0)
        total_h2h = max(1, t1_h2h + t2_h2h)

        t1_recent = np.mean(recent_results[t1.id][-5:]) if recent_results[t1.id] else 0.5
        t2_recent = np.mean(recent_results[t2.id][-5:]) if recent_results[t2.id] else 0.5

        format_code = {"T20": 0, "ODI": 1, "Test": 2}.get(m.match_format, 0)
        toss_t1 = 1 if m.toss_winner_id == t1.id else 0
        toss_bat = 1 if m.toss_decision == "bat" else 0

        rows.append({
            "match_date": m.match_date,
            "t1_win_rate": t1.win_rate / 100.0,
            "t2_win_rate": t2.win_rate / 100.0,
            "t1_bat_strength": t1.batting_strength,
            "t2_bat_strength": t2.batting_strength,
            "t1_bowl_strength": t1.bowling_strength,
            "t2_bowl_strength": t2.bowling_strength,
            "h2h_t1_ratio": t1_h2h / total_h2h,
            "t1_recent_form": float(t1_recent),
            "t2_recent_form": float(t2_recent),
            "format_code": format_code,
            "toss_t1": toss_t1,
            "toss_bat": toss_bat,
            "target_t1_win": 1 if m.winner_id == t1.id else 0,
        })

        # Update chronological trackers AFTER extracting features (no data leakage)
        if m.winner_id == t1.id:
            h2h_wins[(pair, t1.id)] = t1_h2h + 1
            recent_results[t1.id].append(1)
            recent_results[t2.id].append(0)
        else:
            h2h_wins[(pair, t2.id)] = t2_h2h + 1
            recent_results[t1.id].append(0)
            recent_results[t2.id].append(1)

    return pd.DataFrame(rows)


def train_match_model(db: Session) -> dict:
    df = _build_match_features(db)
    feature_cols = [
        "t1_win_rate", "t2_win_rate", "t1_bat_strength", "t2_bat_strength",
        "t1_bowl_strength", "t2_bowl_strength", "h2h_t1_ratio",
        "t1_recent_form", "t2_recent_form", "format_code", "toss_t1", "toss_bat",
    ]

    # Chronological 80/20 split
    split_idx = int(len(df) * 0.8)
    train_df = df.iloc[:split_idx]
    test_df = df.iloc[split_idx:]

    X_train, y_train = train_df[feature_cols], train_df["target_t1_win"]
    X_test, y_test = test_df[feature_cols], test_df["target_t1_win"]

    model = XGBClassifier(
        n_estimators=120,
        max_depth=4,
        learning_rate=0.06,
        subsample=0.85,
        colsample_bytree=0.85,
        random_state=42,
        eval_metric="logloss",
    )
    model.fit(X_train, y_train)

    y_pred = model.predict(X_test)
    y_prob = model.predict_proba(X_test)[:, 1]

    metrics = {
        "accuracy": round(float(accuracy_score(y_test, y_pred)), 4),
        "precision": round(float(precision_score(y_test, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_test, y_pred, zero_division=0)), 4),
        "f1_score": round(float(f1_score(y_test, y_pred, zero_division=0)), 4),
        "roc_auc": round(float(roc_auc_score(y_test, y_prob)), 4) if len(np.unique(y_test)) > 1 else 0.5,
        "confusion_matrix": confusion_matrix(y_test, y_pred).tolist(),
        "train_samples": int(len(X_train)),
        "test_samples": int(len(X_test)),
        "feature_importances": {col: round(float(imp), 4) for col, imp in zip(feature_cols, model.feature_importances_)},
    }

    joblib.dump({"model": model, "features": feature_cols, "metrics": metrics}, MATCH_MODEL_PATH)

    existing = db.query(ModelMetric).filter(ModelMetric.model_name == "match_outcome_prediction").first()
    if existing:
        existing.algorithm = "XGBoost Classifier"
        existing.metrics_json = json.dumps(metrics)
    else:
        db.add(ModelMetric(
            model_name="match_outcome_prediction",
            algorithm="XGBoost Classifier",
            task_type="classification",
            metrics_json=json.dumps(metrics),
        ))
    db.commit()
    return metrics


def predict_match_outcome(db: Session, team1_id: int, team2_id: int, venue: str, match_format: str, toss_winner_id: int, toss_decision: str) -> dict:
    if not os.path.exists(MATCH_MODEL_PATH):
        train_match_model(db)

    bundle = joblib.load(MATCH_MODEL_PATH)
    model = bundle["model"]
    feature_cols = bundle["features"]

    t1 = db.query(Team).filter(Team.id == team1_id).first()
    t2 = db.query(Team).filter(Team.id == team2_id).first()
    if not t1 or not t2:
        raise ValueError("Invalid team IDs provided.")

    h2h_matches = db.query(Match).filter(
        ((Match.team1_id == t1.id) & (Match.team2_id == t2.id)) |
        ((Match.team1_id == t2.id) & (Match.team2_id == t1.id))
    ).all()
    t1_h2h = sum(1 for m in h2h_matches if m.winner_id == t1.id)
    h2h_ratio = t1_h2h / max(1, len(h2h_matches))

    format_code = {"T20": 0, "ODI": 1, "Test": 2}.get(match_format, 0)
    X_input = pd.DataFrame([{
        "t1_win_rate": t1.win_rate / 100.0,
        "t2_win_rate": t2.win_rate / 100.0,
        "t1_bat_strength": t1.batting_strength,
        "t2_bat_strength": t2.batting_strength,
        "t1_bowl_strength": t1.bowling_strength,
        "t2_bowl_strength": t2.bowling_strength,
        "h2h_t1_ratio": h2h_ratio,
        "t1_recent_form": t1.win_rate / 100.0,
        "t2_recent_form": t2.win_rate / 100.0,
        "format_code": format_code,
        "toss_t1": 1 if toss_winner_id == t1.id else 0,
        "toss_bat": 1 if toss_decision == "bat" else 0,
    }])[feature_cols]

    prob_t1 = float(model.predict_proba(X_input)[0][1])
    prob_t2 = 1.0 - prob_t1

    predicted_winner = t1 if prob_t1 >= prob_t2 else t2
    confidence = round(max(prob_t1, prob_t2) * 100, 1)

    factors = [
        f"{t1.name} historical win rate: {t1.win_rate}% vs {t2.name}: {t2.win_rate}%",
        f"Batting strength index: {t1.short_name} ({t1.batting_strength}) vs {t2.short_name} ({t2.batting_strength})",
        f"Bowling strength index: {t1.short_name} ({t1.bowling_strength}) vs {t2.short_name} ({t2.bowling_strength})",
        f"Head-to-head record at {venue} / overall: {t1_h2h} wins for {t1.short_name} in {len(h2h_matches)} meetings",
    ]

    return {
        "team1": {"id": t1.id, "name": t1.name, "short_name": t1.short_name, "win_probability": round(prob_t1 * 100, 2)},
        "team2": {"id": t2.id, "name": t2.name, "short_name": t2.short_name, "win_probability": round(prob_t2 * 100, 2)},
        "predicted_winner": {"id": predicted_winner.id, "name": predicted_winner.name, "short_name": predicted_winner.short_name},
        "confidence": confidence,
        "influencing_factors": factors,
        "model_explanation": "Predictions are statistical estimates generated by an XGBoost Classifier trained on chronological match features. They are not guaranteed outcomes.",
        "model_metrics": bundle["metrics"],
    }
