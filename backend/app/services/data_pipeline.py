import os
import random
from datetime import date, timedelta
import numpy as np
import pandas as pd
from sqlalchemy.orm import Session

from app.database import Base, engine, SessionLocal
from app.models.sport import Sport, Team, Player, Match, PlayerMatchStat

DATASETS_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "datasets"))
os.makedirs(DATASETS_DIR, exist_ok=True)

TEAMS_SEED = [
    ("India", "IND", "India"),
    ("Australia", "AUS", "Australia"),
    ("England", "ENG", "England"),
    ("South Africa", "SA", "South Africa"),
    ("New Zealand", "NZ", "New Zealand"),
    ("Pakistan", "PAK", "Pakistan"),
    ("Sri Lanka", "SL", "Sri Lanka"),
    ("West Indies", "WI", "West Indies"),
    ("Bangladesh", "BAN", "Bangladesh"),
    ("Afghanistan", "AFG", "Afghanistan"),
]

VENUES = [
    "Melbourne Cricket Ground",
    "Wankhede Stadium, Mumbai",
    "Lord's, London",
    "Eden Gardens, Kolkata",
    "Newlands, Cape Town",
    "Narendra Modi Stadium, Ahmedabad",
    "Sydney Cricket Ground",
    "Dubai International Stadium",
]

# (Name, TeamShort, Role, BatStyle, BowlStyle, BaseAvg, BaseSR, BaseWktRate, BaseEcon, IsEmerging)
PLAYERS_SEED = [
    # India
    ("Virat Kohli", "IND", "Batsman", "Right-hand bat", "Right-arm medium", 52.0, 138.0, 0.05, 7.5, 0),
    ("Rohit Sharma", "IND", "Batsman", "Right-hand bat", "Right-arm offbreak", 44.0, 142.0, 0.05, 7.8, 0),
    ("Shubman Gill", "IND", "Batsman", "Right-hand bat", "Right-arm offbreak", 48.0, 136.0, 0.0, 0.0, 0),
    ("Yashasvi Jaiswal", "IND", "Batsman", "Left-hand bat", "Legbreak", 46.0, 152.0, 0.0, 0.0, 1),
    ("Hardik Pandya", "IND", "All-Rounder", "Right-hand bat", "Right-arm fast-medium", 32.0, 146.0, 1.2, 8.2, 0),
    ("Jasprit Bumrah", "IND", "Bowler", "Right-hand bat", "Right-arm fast", 8.0, 95.0, 2.1, 6.4, 0),
    ("Kuldeep Yadav", "IND", "Bowler", "Left-hand bat", "Left-arm wrist-spin", 10.0, 88.0, 1.8, 6.9, 0),
    # Australia
    ("Travis Head", "AUS", "Batsman", "Left-hand bat", "Right-arm offbreak", 43.0, 150.0, 0.3, 7.6, 0),
    ("Steve Smith", "AUS", "Batsman", "Right-hand bat", "Legbreak", 49.0, 125.0, 0.1, 8.0, 0),
    ("Mitchell Marsh", "AUS", "All-Rounder", "Right-hand bat", "Right-arm fast-medium", 34.0, 140.0, 1.0, 8.1, 0),
    ("Pat Cummins", "AUS", "Bowler", "Right-hand bat", "Right-arm fast", 15.0, 118.0, 1.9, 7.1, 0),
    ("Adam Zampa", "AUS", "Bowler", "Right-hand bat", "Legbreak", 7.0, 82.0, 1.7, 7.2, 0),
    ("Jake Fraser-McGurk", "AUS", "Batsman", "Right-hand bat", "Legbreak", 31.0, 164.0, 0.0, 0.0, 1),
    # England
    ("Jos Buttler", "ENG", "Wicketkeeper", "Right-hand bat", "None", 41.0, 145.0, 0.0, 0.0, 0),
    ("Phil Salt", "ENG", "Batsman", "Right-hand bat", "Right-arm offbreak", 36.0, 158.0, 0.0, 0.0, 1),
    ("Ben Stokes", "ENG", "All-Rounder", "Left-hand bat", "Right-arm fast-medium", 37.0, 132.0, 1.1, 7.9, 0),
    ("Jofra Archer", "ENG", "Bowler", "Right-hand bat", "Right-arm fast", 11.0, 105.0, 1.8, 7.3, 0),
    ("Adil Rashid", "ENG", "Bowler", "Right-hand bat", "Legbreak", 9.0, 92.0, 1.6, 7.1, 0),
    # South Africa
    ("Aiden Markram", "SA", "Batsman", "Right-hand bat", "Right-arm offbreak", 40.0, 137.0, 0.4, 7.5, 0),
    ("Heinrich Klaasen", "SA", "Wicketkeeper", "Right-hand bat", "None", 42.0, 160.0, 0.0, 0.0, 0),
    ("Marco Jansen", "SA", "All-Rounder", "Right-hand bat", "Left-arm fast", 22.0, 130.0, 1.5, 7.6, 1),
    ("Kagiso Rabada", "SA", "Bowler", "Left-hand bat", "Right-arm fast", 10.0, 96.0, 1.9, 7.2, 0),
    # New Zealand
    ("Kane Williamson", "NZ", "Batsman", "Right-hand bat", "Right-arm offbreak", 50.0, 124.0, 0.1, 7.4, 0),
    ("Rachin Ravindra", "NZ", "All-Rounder", "Left-hand bat", "Slow left-arm orthodox", 41.0, 138.0, 1.0, 7.2, 1),
    ("Mitchell Santner", "NZ", "All-Rounder", "Left-hand bat", "Slow left-arm orthodox", 24.0, 126.0, 1.4, 6.8, 0),
    ("Trent Boult", "NZ", "Bowler", "Right-hand bat", "Left-arm fast-medium", 9.0, 94.0, 1.8, 7.0, 0),
    # Pakistan
    ("Babar Azam", "PAK", "Batsman", "Right-hand bat", "Right-arm offbreak", 48.0, 129.0, 0.0, 0.0, 0),
    ("Mohammad Rizwan", "PAK", "Wicketkeeper", "Right-hand bat", "None", 45.0, 128.0, 0.0, 0.0, 0),
    ("Shaheen Afridi", "PAK", "Bowler", "Left-hand bat", "Left-arm fast", 12.0, 112.0, 2.0, 7.3, 0),
    ("Saim Ayub", "PAK", "Batsman", "Left-hand bat", "Right-arm offbreak", 34.0, 146.0, 0.3, 7.5, 1),
    # Sri Lanka
    ("Pathum Nissanka", "SL", "Batsman", "Right-hand bat", "None", 40.0, 131.0, 0.0, 0.0, 1),
    ("Wanindu Hasaranga", "SL", "All-Rounder", "Right-hand bat", "Legbreak", 21.0, 142.0, 1.9, 6.9, 0),
    ("Matheesha Pathirana", "SL", "Bowler", "Right-hand bat", "Right-arm fast", 5.0, 75.0, 1.8, 7.5, 1),
    # West Indies
    ("Nicholas Pooran", "WI", "Wicketkeeper", "Left-hand bat", "None", 35.0, 156.0, 0.0, 0.0, 0),
    ("Andre Russell", "WI", "All-Rounder", "Right-hand bat", "Right-arm fast", 26.0, 165.0, 1.3, 8.6, 0),
    ("Alzarri Joseph", "WI", "Bowler", "Right-hand bat", "Right-arm fast", 11.0, 108.0, 1.6, 7.9, 0),
    # Bangladesh
    ("Shakib Al Hasan", "BAN", "All-Rounder", "Left-hand bat", "Slow left-arm orthodox", 33.0, 128.0, 1.5, 6.8, 0),
    ("Towhid Hridoy", "BAN", "Batsman", "Right-hand bat", "None", 36.0, 134.0, 0.0, 0.0, 1),
    ("Mustafizur Rahman", "BAN", "Bowler", "Left-hand bat", "Left-arm fast-medium", 7.0, 80.0, 1.6, 7.3, 0),
    # Afghanistan
    ("Rashid Khan", "AFG", "Bowler", "Right-hand bat", "Legbreak", 18.0, 136.0, 2.1, 6.2, 0),
    ("Rahmanullah Gurbaz", "AFG", "Wicketkeeper", "Right-hand bat", "None", 35.0, 144.0, 0.0, 0.0, 1),
    ("Azmatullah Omarzai", "AFG", "All-Rounder", "Right-hand bat", "Right-arm fast-medium", 31.0, 133.0, 1.2, 7.4, 1),
]


def generate_sample_datasets(num_matches: int = 180, seed: int = 42) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Generates a Cricsheet-aligned sample dataset for Cricket (2022-2026) when external
    Cricsheet CSVs are not yet downloaded. Clearly labeled as sample data.
    """
    rng = np.random.default_rng(seed)
    random.seed(seed)

    start_date = date(2022, 1, 15)
    formats = ["T20", "ODI", "Test"]
    format_weights = [0.55, 0.35, 0.10]

    team_strength = {
        "IND": 0.70, "AUS": 0.68, "ENG": 0.62, "SA": 0.61, "NZ": 0.60,
        "PAK": 0.56, "SL": 0.52, "WI": 0.50, "BAN": 0.46, "AFG": 0.53,
    }

    matches_rows = []
    stats_rows = []

    players_by_team = {}
    for p in PLAYERS_SEED:
        players_by_team.setdefault(p[1], []).append(p)

    for m_idx in range(1, num_matches + 1):
        t1, t2 = random.sample(TEAMS_SEED, 2)
        t1_short, t2_short = t1[1], t2[1]
        m_date = start_date + timedelta(days=int(m_idx * 8))
        m_format = random.choices(formats, weights=format_weights, k=1)[0]
        venue = random.choice(VENUES)
        toss_winner = random.choice([t1_short, t2_short])
        toss_decision = random.choice(["bat", "field"])

        # Determine winner probabilistically from team strength + toss + noise
        s1 = team_strength[t1_short] + (0.03 if toss_winner == t1_short else 0.0)
        s2 = team_strength[t2_short] + (0.03 if toss_winner == t2_short else 0.0)
        p1 = s1 / (s1 + s2)
        winner = t1_short if rng.random() < p1 else t2_short

        base_score = 175 if m_format == "T20" else (285 if m_format == "ODI" else 340)
        t1_score = int(max(95, rng.normal(base_score + (18 if winner == t1_short else -12), 28)))
        t2_score = int(max(90, rng.normal(base_score + (18 if winner == t2_short else -12), 28)))
        if winner == t1_short and t1_score <= t2_score:
            t1_score = t2_score + int(rng.integers(5, 35))
        elif winner == t2_short and t2_score <= t1_score:
            t2_score = t1_score + int(rng.integers(5, 35))

        margin = f"{abs(t1_score - t2_score)} runs" if rng.random() > 0.45 else f"{int(rng.integers(2, 8))} wickets"

        matches_rows.append({
            "match_id": m_idx,
            "match_date": m_date.isoformat(),
            "match_format": m_format,
            "venue": venue,
            "team1_short": t1_short,
            "team2_short": t2_short,
            "toss_winner_short": toss_winner,
            "toss_decision": toss_decision,
            "winner_short": winner,
            "team1_score": t1_score,
            "team2_score": t2_score,
            "margin": margin,
            "data_source": "Cricsheet-Aligned Sample",
        })

        # Generate player stats for both teams
        for team_short, opp_short in [(t1_short, t2_short), (t2_short, t1_short)]:
            for pos, p in enumerate(players_by_team.get(team_short, []), start=1):
                name, _, role, _, _, base_avg, base_sr, base_wkt, base_econ, is_emerging = p
                format_mult = 1.0 if m_format == "T20" else (1.25 if m_format == "ODI" else 1.45)
                # Slight upward trend for emerging players
                trend = 1.0 + (0.0012 * m_idx if is_emerging else 0.0)
                runs = int(max(0, rng.gamma(shape=2.0, scale=(base_avg * format_mult * trend) / 2.0)))
                sr_noise = max(55.0, rng.normal(base_sr * (0.95 if m_format == "ODI" else (0.72 if m_format == "Test" else 1.0)), 18.0))
                balls = max(1, int(round((runs / sr_noise) * 100))) if runs > 0 else int(rng.integers(1, 6))
                fours = int(runs * 0.45 // 4)
                sixes = int(runs * 0.20 // 6)
                dismissed = 1 if rng.random() < 0.82 else 0

                overs = 0.0
                wkts = 0
                runs_conc = 0
                econ = 0.0
                if base_wkt > 0.05:
                    max_overs = 4 if m_format == "T20" else (10 if m_format == "ODI" else 18)
                    overs = float(rng.integers(max(2, max_overs // 2), max_overs + 1))
                    wkts = int(min(6, rng.poisson(base_wkt * (1.1 if m_format != "T20" else 1.0))))
                    econ = round(max(3.2, rng.normal(base_econ, 1.4)), 2)
                    runs_conc = int(round(overs * econ))

                perf_cat = "High" if (runs >= 45 or wkts >= 3) else ("Medium" if (runs >= 20 or wkts >= 1) else "Low")

                stats_rows.append({
                    "match_id": m_idx,
                    "player_name": name,
                    "team_short": team_short,
                    "opponent_short": opp_short,
                    "match_format": m_format,
                    "venue": venue,
                    "batting_position": min(11, pos),
                    "runs_scored": runs,
                    "balls_faced": balls,
                    "fours": fours,
                    "sixes": sixes,
                    "strike_rate": round((runs / balls) * 100, 2) if balls > 0 else 0.0,
                    "dismissed": dismissed,
                    "overs_bowled": overs,
                    "runs_conceded": runs_conc,
                    "wickets_taken": wkts,
                    "economy_rate": econ,
                    "performance_category": perf_cat,
                })

    matches_df = pd.DataFrame(matches_rows)
    stats_df = pd.DataFrame(stats_rows)

    matches_df.to_csv(os.path.join(DATASETS_DIR, "cricket_matches.csv"), index=False)
    stats_df.to_csv(os.path.join(DATASETS_DIR, "player_match_stats.csv"), index=False)
    return matches_df, stats_df


def clean_and_load_database(db: Session) -> dict:
    """Loads datasets into SQLite, cleans missing values, and computes aggregated stats."""
    matches_csv = os.path.join(DATASETS_DIR, "cricket_matches.csv")
    stats_csv = os.path.join(DATASETS_DIR, "player_match_stats.csv")

    if not os.path.exists(matches_csv) or not os.path.exists(stats_csv):
        matches_df, stats_df = generate_sample_datasets()
    else:
        matches_df = pd.read_csv(matches_csv)
        stats_df = pd.read_csv(stats_csv)

    # Clean missing values & standardize names
    matches_df = matches_df.dropna(subset=["team1_short", "team2_short", "winner_short"]).copy()
    stats_df = stats_df.fillna({"runs_scored": 0, "balls_faced": 1, "wickets_taken": 0, "overs_bowled": 0.0, "runs_conceded": 0, "economy_rate": 0.0}).copy()

    # Clear existing data for clean idempotent reload
    db.query(PlayerMatchStat).delete()
    db.query(Match).delete()
    db.query(Player).delete()
    db.query(Team).delete()
    db.query(Sport).delete()
    db.commit()

    cricket = Sport(name="Cricket", code="CRICKET", description="International Cricket (T20, ODI, Test)")
    db.add(cricket)
    db.flush()

    team_map = {}
    for name, short, country in TEAMS_SEED:
        t = Team(sport_id=cricket.id, name=name, short_name=short, country=country)
        db.add(t)
        db.flush()
        team_map[short] = t

    player_map = {}
    for p in PLAYERS_SEED:
        name, team_short, role, bat_style, bowl_style, _, _, _, _, is_emerging = p
        pl = Player(
            sport_id=cricket.id,
            team_id=team_map[team_short].id,
            name=name,
            role=role,
            batting_style=bat_style,
            bowling_style=bowl_style,
            is_emerging=is_emerging,
        )
        db.add(pl)
        db.flush()
        player_map[name] = pl

    match_map = {}
    for _, row in matches_df.iterrows():
        m = Match(
            sport_id=cricket.id,
            match_date=date.fromisoformat(str(row["match_date"])),
            match_format=str(row["match_format"]),
            venue=str(row["venue"]),
            team1_id=team_map[row["team1_short"]].id,
            team2_id=team_map[row["team2_short"]].id,
            toss_winner_id=team_map[row["toss_winner_short"]].id,
            toss_decision=str(row["toss_decision"]),
            winner_id=team_map[row["winner_short"]].id,
            team1_score=int(row["team1_score"]),
            team2_score=int(row["team2_score"]),
            margin=str(row["margin"]),
            data_source=str(row.get("data_source", "Cricsheet-Aligned Sample")),
        )
        db.add(m)
        db.flush()
        match_map[int(row["match_id"])] = m

    stat_objects = []
    for _, row in stats_df.iterrows():
        pl = player_map.get(row["player_name"])
        m = match_map.get(int(row["match_id"]))
        opp = team_map.get(row["opponent_short"])
        if not pl or not m or not opp:
            continue
        stat_objects.append(
            PlayerMatchStat(
                player_id=pl.id,
                match_id=m.id,
                opponent_team_id=opp.id,
                match_format=str(row["match_format"]),
                venue=str(row["venue"]),
                batting_position=int(row["batting_position"]),
                runs_scored=int(row["runs_scored"]),
                balls_faced=int(row["balls_faced"]),
                fours=int(row["fours"]),
                sixes=int(row["sixes"]),
                strike_rate=float(row["strike_rate"]),
                dismissed=int(row["dismissed"]),
                overs_bowled=float(row["overs_bowled"]),
                runs_conceded=int(row["runs_conceded"]),
                wickets_taken=int(row["wickets_taken"]),
                economy_rate=float(row["economy_rate"]),
                performance_category=str(row["performance_category"]),
            )
        )
    db.bulk_save_objects(stat_objects)
    db.commit()

    # Aggregate team statistics
    for short, t in team_map.items():
        t_matches = db.query(Match).filter((Match.team1_id == t.id) | (Match.team2_id == t.id)).all()
        t.matches_played = len(t_matches)
        t.wins = sum(1 for m in t_matches if m.winner_id == t.id)
        t.losses = t.matches_played - t.wins
        t.win_rate = round((t.wins / t.matches_played) * 100, 2) if t.matches_played else 0.0
        scored = [m.team1_score if m.team1_id == t.id else m.team2_score for m in t_matches]
        conceded = [m.team2_score if m.team1_id == t.id else m.team1_score for m in t_matches]
        t.avg_runs_scored = round(float(np.mean(scored)), 2) if scored else 0.0
        t.avg_runs_conceded = round(float(np.mean(conceded)), 2) if conceded else 0.0
        t.batting_strength = round(min(99.0, max(35.0, (t.avg_runs_scored / 260.0) * 75.0)), 2)
        t.bowling_strength = round(min(99.0, max(35.0, 100.0 - (t.avg_runs_conceded / 300.0) * 50.0)), 2)

    # Aggregate player statistics
    for name, pl in player_map.items():
        p_stats = db.query(PlayerMatchStat).filter(PlayerMatchStat.player_id == pl.id).order_by(PlayerMatchStat.match_id.asc()).all()
        if not p_stats:
            continue
        pl.matches_played = len(p_stats)
        pl.innings_batted = len(p_stats)
        runs_list = [s.runs_scored for s in p_stats]
        balls_list = [s.balls_faced for s in p_stats]
        dismissals = max(1, sum(s.dismissed for s in p_stats))
        pl.total_runs = int(sum(runs_list))
        pl.highest_score = int(max(runs_list))
        pl.batting_avg = round(pl.total_runs / dismissals, 2)
        pl.strike_rate = round((pl.total_runs / max(1, sum(balls_list))) * 100, 2)
        pl.fifties = sum(1 for r in runs_list if 50 <= r < 100)
        pl.hundreds = sum(1 for r in runs_list if r >= 100)

        wkts_list = [s.wickets_taken for s in p_stats]
        overs_list = [s.overs_bowled for s in p_stats if s.overs_bowled > 0]
        conc_list = [s.runs_conceded for s in p_stats if s.overs_bowled > 0]
        pl.total_wickets = int(sum(wkts_list))
        pl.bowling_avg = round(sum(conc_list) / max(1, pl.total_wickets), 2) if pl.total_wickets > 0 else 0.0
        pl.economy_rate = round(sum(conc_list) / max(1.0, sum(overs_list)), 2) if overs_list else 0.0

        best_s = max(p_stats, key=lambda s: (s.wickets_taken, -s.runs_conceded))
        pl.best_bowling = f"{best_s.wickets_taken}/{best_s.runs_conceded}" if best_s.wickets_taken > 0 else "0/0"

        # Consistency (inverse of coefficient of variation, scaled 0-100)
        mean_r = float(np.mean(runs_list))
        std_r = float(np.std(runs_list))
        cv = std_r / max(1.0, mean_r)
        pl.consistency_score = round(max(20.0, min(98.0, 100.0 - cv * 35.0)), 2)

        # Recent form (last 5 matches)
        recent = p_stats[-5:]
        recent_runs = np.mean([s.runs_scored for s in recent])
        recent_wkts = np.mean([s.wickets_taken for s in recent])
        pl.recent_form_score = round(min(99.0, max(20.0, recent_runs * 1.1 + recent_wkts * 18.0)), 2)

        # Impact score
        pl.impact_score = round(
            min(99.0, (pl.batting_avg * 0.45) + (pl.strike_rate * 0.15) + (pl.total_wickets * 0.35) + (pl.recent_form_score * 0.2)),
            2,
        )

    db.commit()
    return {"teams": len(team_map), "players": len(player_map), "matches": len(match_map), "stats": len(stat_objects)}


if __name__ == "__main__":
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        summary = clean_and_load_database(db)
        print("Database populated successfully:", summary)
    finally:
        db.close()
