from sqlalchemy.orm import Session
from app.models.sport import Player, Team


def compute_player_rankings(db: Session, role_filter: str | None = None, limit: int = 20) -> list[dict]:
    query = db.query(Player, Team).join(Team, Player.team_id == Team.id)
    if role_filter and role_filter != "All":
        query = query.filter(Player.role == role_filter)

    results = []
    for player, team in query.all():
        if player.role in ("Batsman", "Wicketkeeper"):
            score = (
                (player.batting_avg * 0.35)
                + (player.strike_rate * 0.15)
                + (player.consistency_score * 0.25)
                + (player.recent_form_score * 0.25)
            )
        elif player.role == "Bowler":
            econ_bonus = max(0.0, (10.0 - player.economy_rate) * 6.0) if player.economy_rate > 0 else 0.0
            score = (
                (player.total_wickets * 0.45)
                + (econ_bonus * 0.25)
                + (player.consistency_score * 0.15)
                + (player.recent_form_score * 0.15)
            )
        else:  # All-Rounder
            econ_bonus = max(0.0, (10.0 - player.economy_rate) * 4.0) if player.economy_rate > 0 else 0.0
            score = (
                (player.batting_avg * 0.25)
                + (player.total_wickets * 0.25)
                + (player.strike_rate * 0.10)
                + (econ_bonus * 0.15)
                + (player.recent_form_score * 0.25)
            )

        results.append({
            "player_id": player.id,
            "name": player.name,
            "team": team.short_name,
            "team_name": team.name,
            "role": player.role,
            "batting_avg": player.batting_avg,
            "strike_rate": player.strike_rate,
            "total_wickets": player.total_wickets,
            "economy_rate": player.economy_rate,
            "recent_form_score": player.recent_form_score,
            "ranking_score": round(score, 2),
            "cluster_label": player.cluster_label,
        })

    results.sort(key=lambda x: x["ranking_score"], reverse=True)
    for idx, item in enumerate(results, start=1):
        item["rank"] = idx
    return results[:limit]
