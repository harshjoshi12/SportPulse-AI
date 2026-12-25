import json
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import desc

from app.database import get_db
from app.models.sport import Player, Team, Match, PlayerMatchStat, ModelMetric
from app.schemas.analytics import (
    PlayerCompareRequest,
    MatchPredictRequest,
    PlayerPredictRequest,
)
from app.ml.match_prediction import predict_match_outcome
from app.ml.player_prediction import predict_player_performance
from app.ml.player_ranking import compute_player_rankings

router = APIRouter(prefix="/api", tags=["Sports Analytics"])


@router.get("/dashboard")
def get_dashboard(db: Session = Depends(get_db)):
    total_players = db.query(Player).count()
    total_matches = db.query(Match).count()
    total_teams = db.query(Team).count()

    top_players = (
        db.query(Player, Team)
        .join(Team, Player.team_id == Team.id)
        .order_by(desc(Player.impact_score))
        .limit(6)
        .all()
    )
    best_bat_avg = (
        db.query(Player, Team)
        .join(Team, Player.team_id == Team.id)
        .filter(Player.innings_batted >= 5)
        .order_by(desc(Player.batting_avg))
        .first()
    )
    highest_sr = (
        db.query(Player, Team)
        .join(Team, Player.team_id == Team.id)
        .filter(Player.innings_batted >= 5)
        .order_by(desc(Player.strike_rate))
        .first()
    )
    teams = db.query(Team).order_by(desc(Team.win_rate)).all()

    # Recent match trends (last 10 matches)
    recent_matches = db.query(Match).order_by(desc(Match.match_date)).limit(10).all()
    recent_trends = [
        {
            "date": m.match_date.isoformat(),
            "format": m.match_format,
            "team1_score": m.team1_score,
            "team2_score": m.team2_score,
            "venue": m.venue,
        }
        for m in reversed(recent_matches)
    ]

    return {
        "kpis": {
            "total_players": total_players,
            "total_matches": total_matches,
            "total_teams": total_teams,
            "best_batting_avg": {
                "player": best_bat_avg[0].name if best_bat_avg else "N/A",
                "team": best_bat_avg[1].short_name if best_bat_avg else "",
                "value": best_bat_avg[0].batting_avg if best_bat_avg else 0.0,
            },
            "highest_strike_rate": {
                "player": highest_sr[0].name if highest_sr else "N/A",
                "team": highest_sr[1].short_name if highest_sr else "",
                "value": highest_sr[0].strike_rate if highest_sr else 0.0,
            },
        },
        "top_players": [
            {
                "id": p.id,
                "name": p.name,
                "team": t.short_name,
                "role": p.role,
                "batting_avg": p.batting_avg,
                "strike_rate": p.strike_rate,
                "total_wickets": p.total_wickets,
                "impact_score": p.impact_score,
                "cluster_label": p.cluster_label,
            }
            for p, t in top_players
        ],
        "team_comparison": [
            {
                "id": t.id,
                "name": t.name,
                "short_name": t.short_name,
                "win_rate": t.win_rate,
                "batting_strength": t.batting_strength,
                "bowling_strength": t.bowling_strength,
            }
            for t in teams
        ],
        "recent_trends": recent_trends,
    }


@router.get("/players")
def list_players(
    search: Optional[str] = Query(None),
    team_id: Optional[int] = Query(None),
    role: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    query = db.query(Player, Team).join(Team, Player.team_id == Team.id)
    if search:
        query = query.filter(Player.name.ilike(f"%{search}%"))
    if team_id:
        query = query.filter(Player.team_id == team_id)
    if role and role != "All":
        query = query.filter(Player.role == role)

    rows = query.order_by(desc(Player.impact_score)).all()
    return [
        {
            "id": p.id,
            "name": p.name,
            "team_id": t.id,
            "team": t.short_name,
            "team_name": t.name,
            "role": p.role,
            "matches_played": p.matches_played,
            "total_runs": p.total_runs,
            "batting_avg": p.batting_avg,
            "strike_rate": p.strike_rate,
            "total_wickets": p.total_wickets,
            "economy_rate": p.economy_rate,
            "recent_form_score": p.recent_form_score,
            "impact_score": p.impact_score,
            "cluster_label": p.cluster_label,
            "is_emerging": bool(p.is_emerging),
        }
        for p, t in rows
    ]


@router.get("/players/{player_id}")
def get_player(player_id: int, db: Session = Depends(get_db)):
    row = (
        db.query(Player, Team)
        .join(Team, Player.team_id == Team.id)
        .filter(Player.id == player_id)
        .first()
    )
    if not row:
        raise HTTPException(status_code=404, detail="Player not found")
    p, t = row

    strengths = []
    weaknesses = []
    if p.batting_avg >= 40:
        strengths.append(f"High batting average ({p.batting_avg})")
    elif p.role in ("Batsman", "Wicketkeeper") and p.batting_avg < 32:
        weaknesses.append(f"Below-par batting average ({p.batting_avg})")
    if p.strike_rate >= 140:
        strengths.append(f"Explosive strike rate ({p.strike_rate})")
    elif p.role in ("Batsman", "Wicketkeeper") and p.strike_rate < 120:
        weaknesses.append(f"Moderate scoring rate ({p.strike_rate} SR)")
    if p.total_wickets >= 25:
        strengths.append(f"Consistent wicket-taker ({p.total_wickets} wickets)")
    if p.economy_rate > 0 and p.economy_rate <= 7.1:
        strengths.append(f"Economical bowling ({p.economy_rate} econ)")
    elif p.economy_rate > 8.2:
        weaknesses.append(f"Expensive economy rate ({p.economy_rate})")
    if p.consistency_score >= 70:
        strengths.append(f"High consistency ({p.consistency_score}/100)")
    if not strengths:
        strengths.append("Balanced squad contributor")
    if not weaknesses:
        weaknesses.append("No major statistical weaknesses identified")

    return {
        "id": p.id,
        "name": p.name,
        "team": t.name,
        "team_short": t.short_name,
        "role": p.role,
        "batting_style": p.batting_style,
        "bowling_style": p.bowling_style,
        "matches_played": p.matches_played,
        "total_runs": p.total_runs,
        "highest_score": p.highest_score,
        "batting_avg": p.batting_avg,
        "strike_rate": p.strike_rate,
        "fifties": p.fifties,
        "hundreds": p.hundreds,
        "total_wickets": p.total_wickets,
        "bowling_avg": p.bowling_avg,
        "economy_rate": p.economy_rate,
        "best_bowling": p.best_bowling,
        "consistency_score": p.consistency_score,
        "recent_form_score": p.recent_form_score,
        "impact_score": p.impact_score,
        "cluster_label": p.cluster_label,
        "is_emerging": bool(p.is_emerging),
        "strengths": strengths,
        "weaknesses": weaknesses,
    }


@router.get("/players/{player_id}/statistics")
def get_player_statistics(player_id: int, db: Session = Depends(get_db)):
    player = db.query(Player).filter(Player.id == player_id).first()
    if not player:
        raise HTTPException(status_code=404, detail="Player not found")

    stats = (
        db.query(PlayerMatchStat, Match, Team)
        .join(Match, PlayerMatchStat.match_id == Match.id)
        .join(Team, PlayerMatchStat.opponent_team_id == Team.id)
        .filter(PlayerMatchStat.player_id == player_id)
        .order_by(Match.match_date.asc())
        .all()
    )

    recent_matches = [
        {
            "date": m.match_date.isoformat(),
            "opponent": opp.short_name,
            "format": s.match_format,
            "venue": s.venue,
            "runs": s.runs_scored,
            "balls": s.balls_faced,
            "strike_rate": s.strike_rate,
            "wickets": s.wickets_taken,
            "economy": s.economy_rate,
            "category": s.performance_category,
        }
        for s, m, opp in stats[-15:]
    ]

    return {
        "player_id": player.id,
        "player_name": player.name,
        "recent_matches": recent_matches,
    }


@router.post("/players/compare")
def compare_players(payload: PlayerCompareRequest, db: Session = Depends(get_db)):
    if payload.player1_id == payload.player2_id:
        raise HTTPException(status_code=400, detail="Please select two different players to compare.")
    p1 = get_player(payload.player1_id, db)
    p2 = get_player(payload.player2_id, db)
    return {"player1": p1, "player2": p2}


@router.post("/predict/match")
def predict_match(payload: MatchPredictRequest, db: Session = Depends(get_db)):
    if payload.team1_id == payload.team2_id:
        raise HTTPException(status_code=400, detail="Team 1 and Team 2 must be different.")
    try:
        return predict_match_outcome(
            db,
            payload.team1_id,
            payload.team2_id,
            payload.venue,
            payload.match_format,
            payload.toss_winner_id,
            payload.toss_decision,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.post("/predict/player")
def predict_player(payload: PlayerPredictRequest, db: Session = Depends(get_db)):
    try:
        return predict_player_performance(
            db,
            payload.player_id,
            payload.opponent_team_id,
            payload.venue,
            payload.match_format,
            payload.batting_position,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.get("/teams")
def list_teams(db: Session = Depends(get_db)):
    teams = db.query(Team).order_by(desc(Team.win_rate)).all()
    return [
        {
            "id": t.id,
            "name": t.name,
            "short_name": t.short_name,
            "country": t.country,
            "matches_played": t.matches_played,
            "wins": t.wins,
            "losses": t.losses,
            "win_rate": t.win_rate,
            "avg_runs_scored": t.avg_runs_scored,
            "avg_runs_conceded": t.avg_runs_conceded,
            "batting_strength": t.batting_strength,
            "bowling_strength": t.bowling_strength,
        }
        for t in teams
    ]


@router.get("/teams/{team_id}")
def get_team_detail(team_id: int, db: Session = Depends(get_db)):
    t = db.query(Team).filter(Team.id == team_id).first()
    if not t:
        raise HTTPException(status_code=404, detail="Team not found")

    matches = (
        db.query(Match)
        .filter((Match.team1_id == t.id) | (Match.team2_id == t.id))
        .order_by(desc(Match.match_date))
        .limit(12)
        .all()
    )
    teams_map = {tm.id: tm.short_name for tm in db.query(Team).all()}

    recent_history = [
        {
            "date": m.match_date.isoformat(),
            "format": m.match_format,
            "venue": m.venue,
            "opponent": teams_map.get(m.team2_id if m.team1_id == t.id else m.team1_id, ""),
            "result": "Won" if m.winner_id == t.id else "Lost",
            "margin": m.margin,
        }
        for m in matches
    ]

    return {
        "id": t.id,
        "name": t.name,
        "short_name": t.short_name,
        "matches_played": t.matches_played,
        "wins": t.wins,
        "losses": t.losses,
        "win_rate": t.win_rate,
        "avg_runs_scored": t.avg_runs_scored,
        "avg_runs_conceded": t.avg_runs_conceded,
        "batting_strength": t.batting_strength,
        "bowling_strength": t.bowling_strength,
        "recent_history": recent_history,
    }


@router.get("/rankings")
def get_rankings(role: Optional[str] = Query("All"), limit: int = Query(20, ge=1, le=50), db: Session = Depends(get_db)):
    return compute_player_rankings(db, role_filter=role, limit=limit)


@router.get("/insights")
def get_ai_insights(db: Session = Depends(get_db)):
    in_form = db.query(Player, Team).join(Team, Player.team_id == Team.id).order_by(desc(Player.recent_form_score)).first()
    consistent = db.query(Player, Team).join(Team, Player.team_id == Team.id).order_by(desc(Player.consistency_score)).first()
    strongest_bowl = db.query(Team).order_by(desc(Team.bowling_strength)).first()
    strongest_bat = db.query(Team).order_by(desc(Team.batting_strength)).first()
    emerging = (
        db.query(Player, Team)
        .join(Team, Player.team_id == Team.id)
        .filter(Player.is_emerging == 1)
        .order_by(desc(Player.impact_score))
        .first()
    )

    insights = []
    if in_form:
        p, t = in_form
        insights.append({
            "category": "Current Form",
            "title": f"{p.name} ({t.short_name}) leads recent form",
            "summary": f"{p.name} holds the highest recent form index ({p.recent_form_score}/100) across the last 5 matches, averaging {p.batting_avg} at a strike rate of {p.strike_rate}.",
            "supporting_data": {"player": p.name, "form_score": p.recent_form_score, "batting_avg": p.batting_avg},
            "source": "Statistical Engine",
        })
    if consistent:
        p, t = consistent
        insights.append({
            "category": "Pressure & Consistency",
            "title": f"Most consistent performer: {p.name}",
            "summary": f"With a consistency score of {p.consistency_score}/100, {p.name} ({t.short_name}) demonstrates the lowest variance in match-to-match output.",
            "supporting_data": {"player": p.name, "consistency_score": p.consistency_score},
            "source": "Statistical Engine",
        })
    if strongest_bowl:
        insights.append({
            "category": "Team Bowling",
            "title": f"{strongest_bowl.name} boasts the strongest bowling unit",
            "summary": f"{strongest_bowl.name} leads with a bowling strength index of {strongest_bowl.bowling_strength}/100, conceding an average of {strongest_bowl.avg_runs_conceded} runs per match.",
            "supporting_data": {"team": strongest_bowl.name, "bowling_strength": strongest_bowl.bowling_strength},
            "source": "Statistical Engine",
        })
    if strongest_bat:
        insights.append({
            "category": "Team Batting",
            "title": f"{strongest_bat.name} tops batting firepower",
            "summary": f"{strongest_bat.name} averages {strongest_bat.avg_runs_scored} runs per match with a batting strength index of {strongest_bat.batting_strength}/100.",
            "supporting_data": {"team": strongest_bat.name, "batting_strength": strongest_bat.batting_strength},
            "source": "Statistical Engine",
        })
    if emerging:
        p, t = emerging
        insights.append({
            "category": "Emerging Talent",
            "title": f"Underrated rising star: {p.name} ({t.short_name})",
            "summary": f"{p.name} ({p.role}) shows a strong upward trajectory with an impact score of {p.impact_score} and cluster profile '{p.cluster_label}'.",
            "supporting_data": {"player": p.name, "impact_score": p.impact_score, "cluster": p.cluster_label},
            "source": "K-Means & Impact Engine",
        })

    return {"insights": insights}


@router.get("/models/metrics")
def get_model_metrics(db: Session = Depends(get_db)):
    rows = db.query(ModelMetric).all()
    return [
        {
            "model_name": r.model_name,
            "algorithm": r.algorithm,
            "task_type": r.task_type,
            "metrics": json.loads(r.metrics_json),
            "trained_at": r.trained_at.isoformat() if r.trained_at else None,
        }
        for r in rows
    ]
