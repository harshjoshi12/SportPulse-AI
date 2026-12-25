from sqlalchemy import Column, Integer, String, Float, Date, ForeignKey, Text, DateTime
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base


class Sport(Base):
    """Multi-sport registry enabling future expansion (Cricket, Football, Basketball, etc.)."""
    __tablename__ = "sports"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(50), unique=True, nullable=False, index=True)
    code = Column(String(20), unique=True, nullable=False)
    description = Column(Text, nullable=True)

    teams = relationship("Team", back_populates="sport")
    players = relationship("Player", back_populates="sport")
    matches = relationship("Match", back_populates="sport")


class Team(Base):
    __tablename__ = "teams"

    id = Column(Integer, primary_key=True, index=True)
    sport_id = Column(Integer, ForeignKey("sports.id"), nullable=False, index=True)
    name = Column(String(100), unique=True, nullable=False, index=True)
    short_name = Column(String(15), nullable=False)
    country = Column(String(60), nullable=True)
    matches_played = Column(Integer, default=0)
    wins = Column(Integer, default=0)
    losses = Column(Integer, default=0)
    win_rate = Column(Float, default=0.0)
    avg_runs_scored = Column(Float, default=0.0)
    avg_runs_conceded = Column(Float, default=0.0)
    batting_strength = Column(Float, default=50.0)
    bowling_strength = Column(Float, default=50.0)

    sport = relationship("Sport", back_populates="teams")
    players = relationship("Player", back_populates="team")


class Player(Base):
    __tablename__ = "players"

    id = Column(Integer, primary_key=True, index=True)
    sport_id = Column(Integer, ForeignKey("sports.id"), nullable=False, index=True)
    team_id = Column(Integer, ForeignKey("teams.id"), nullable=False, index=True)
    name = Column(String(120), nullable=False, index=True)
    role = Column(String(40), nullable=False, index=True)  # Batsman, Bowler, All-Rounder, Wicketkeeper
    batting_style = Column(String(40), nullable=True)
    bowling_style = Column(String(40), nullable=True)
    matches_played = Column(Integer, default=0)
    innings_batted = Column(Integer, default=0)
    total_runs = Column(Integer, default=0)
    highest_score = Column(Integer, default=0)
    batting_avg = Column(Float, default=0.0)
    strike_rate = Column(Float, default=0.0)
    fifties = Column(Integer, default=0)
    hundreds = Column(Integer, default=0)
    total_wickets = Column(Integer, default=0)
    bowling_avg = Column(Float, default=0.0)
    economy_rate = Column(Float, default=0.0)
    best_bowling = Column(String(20), default="0/0")
    consistency_score = Column(Float, default=0.0)
    recent_form_score = Column(Float, default=0.0)
    impact_score = Column(Float, default=0.0)
    cluster_label = Column(String(60), nullable=True)
    is_emerging = Column(Integer, default=0)  # 1 if identified as emerging/underrated

    sport = relationship("Sport", back_populates="players")
    team = relationship("Team", back_populates="players")
    match_stats = relationship("PlayerMatchStat", back_populates="player")


class Match(Base):
    __tablename__ = "matches"

    id = Column(Integer, primary_key=True, index=True)
    sport_id = Column(Integer, ForeignKey("sports.id"), nullable=False, index=True)
    match_date = Column(Date, nullable=False, index=True)
    match_format = Column(String(20), nullable=False, index=True)  # T20, ODI, Test
    venue = Column(String(120), nullable=False, index=True)
    team1_id = Column(Integer, ForeignKey("teams.id"), nullable=False)
    team2_id = Column(Integer, ForeignKey("teams.id"), nullable=False)
    toss_winner_id = Column(Integer, ForeignKey("teams.id"), nullable=True)
    toss_decision = Column(String(15), nullable=True)  # bat, field
    winner_id = Column(Integer, ForeignKey("teams.id"), nullable=True)
    team1_score = Column(Integer, default=0)
    team2_score = Column(Integer, default=0)
    margin = Column(String(60), nullable=True)
    data_source = Column(String(60), default="Cricsheet-Aligned Sample")

    sport = relationship("Sport", back_populates="matches")
    player_stats = relationship("PlayerMatchStat", back_populates="match")


class PlayerMatchStat(Base):
    __tablename__ = "player_match_stats"

    id = Column(Integer, primary_key=True, index=True)
    player_id = Column(Integer, ForeignKey("players.id"), nullable=False, index=True)
    match_id = Column(Integer, ForeignKey("matches.id"), nullable=False, index=True)
    opponent_team_id = Column(Integer, ForeignKey("teams.id"), nullable=False)
    match_format = Column(String(20), nullable=False)
    venue = Column(String(120), nullable=False)
    batting_position = Column(Integer, default=4)
    runs_scored = Column(Integer, default=0)
    balls_faced = Column(Integer, default=0)
    fours = Column(Integer, default=0)
    sixes = Column(Integer, default=0)
    strike_rate = Column(Float, default=0.0)
    dismissed = Column(Integer, default=1)
    overs_bowled = Column(Float, default=0.0)
    runs_conceded = Column(Integer, default=0)
    wickets_taken = Column(Integer, default=0)
    economy_rate = Column(Float, default=0.0)
    performance_category = Column(String(30), nullable=True)  # High, Medium, Low

    player = relationship("Player", back_populates="match_stats")
    match = relationship("Match", back_populates="player_stats")


class ModelMetric(Base):
    """Stores actual evaluated ML model metrics for transparency in the UI and API."""
    __tablename__ = "model_metrics"

    id = Column(Integer, primary_key=True, index=True)
    model_name = Column(String(80), unique=True, nullable=False)
    algorithm = Column(String(80), nullable=False)
    task_type = Column(String(40), nullable=False)  # classification, regression, clustering
    metrics_json = Column(Text, nullable=False)
    trained_at = Column(DateTime(timezone=True), server_default=func.now())
