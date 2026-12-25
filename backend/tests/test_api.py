import os
import sys
from fastapi.testclient import TestClient

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.main import app

client = TestClient(app)


def test_health():
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json()["status"] == "healthy"


def test_dashboard():
    res = client.get("/api/dashboard")
    assert res.status_code == 200
    data = res.json()
    assert data["kpis"]["total_players"] > 0
    assert data["kpis"]["total_matches"] > 0
    assert len(data["top_players"]) > 0


def test_players_and_compare():
    res = client.get("/api/players")
    assert res.status_code == 200
    players = res.json()
    assert len(players) >= 2

    p1_id, p2_id = players[0]["id"], players[1]["id"]
    detail = client.get(f"/api/players/{p1_id}")
    assert detail.status_code == 200
    assert "strengths" in detail.json()

    stats = client.get(f"/api/players/{p1_id}/statistics")
    assert stats.status_code == 200
    assert "recent_matches" in stats.json()

    cmp_res = client.post("/api/players/compare", json={"player1_id": p1_id, "player2_id": p2_id})
    assert cmp_res.status_code == 200
    assert cmp_res.json()["player1"]["id"] == p1_id


def test_predictions():
    teams = client.get("/api/teams").json()
    players = client.get("/api/players").json()

    match_res = client.post("/api/predict/match", json={
        "team1_id": teams[0]["id"],
        "team2_id": teams[1]["id"],
        "venue": "Melbourne Cricket Ground",
        "match_format": "T20",
        "toss_winner_id": teams[0]["id"],
        "toss_decision": "bat",
    })
    assert match_res.status_code == 200
    m_data = match_res.json()
    assert "predicted_winner" in m_data
    assert abs(m_data["team1"]["win_probability"] + m_data["team2"]["win_probability"] - 100.0) < 0.2

    player_res = client.post("/api/predict/player", json={
        "player_id": players[0]["id"],
        "opponent_team_id": teams[1]["id"],
        "venue": "Wankhede Stadium, Mumbai",
        "match_format": "ODI",
        "batting_position": 3,
    })
    assert player_res.status_code == 200
    assert "expected_runs" in player_res.json()["prediction"]


def test_teams_rankings_insights_metrics():
    teams = client.get("/api/teams").json()
    assert len(teams) > 0
    t_detail = client.get(f"/api/teams/{teams[0]['id']}")
    assert t_detail.status_code == 200

    rankings = client.get("/api/rankings?role=Batsman&limit=10")
    assert rankings.status_code == 200
    assert len(rankings.json()) > 0

    insights = client.get("/api/insights")
    assert insights.status_code == 200
    assert len(insights.json()["insights"]) > 0

    metrics = client.get("/api/models/metrics")
    assert metrics.status_code == 200
    assert len(metrics.json()) >= 3
