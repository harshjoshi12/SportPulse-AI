from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any


class PlayerCompareRequest(BaseModel):
    player1_id: int = Field(..., gt=0)
    player2_id: int = Field(..., gt=0)


class MatchPredictRequest(BaseModel):
    team1_id: int = Field(..., gt=0)
    team2_id: int = Field(..., gt=0)
    venue: str = Field(..., min_length=2, max_length=120)
    match_format: str = Field(..., pattern="^(T20|ODI|Test)$")
    toss_winner_id: int = Field(..., gt=0)
    toss_decision: str = Field(..., pattern="^(bat|field)$")


class PlayerPredictRequest(BaseModel):
    player_id: int = Field(..., gt=0)
    opponent_team_id: int = Field(..., gt=0)
    venue: str = Field(..., min_length=2, max_length=120)
    match_format: str = Field(..., pattern="^(T20|ODI|Test)$")
    batting_position: int = Field(default=4, ge=1, le=11)


class InsightResponse(BaseModel):
    category: str
    title: str
    summary: str
    supporting_data: Dict[str, Any]
    source: str = "Statistical Engine"
