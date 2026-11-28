# schemas.py
from pydantic import BaseModel, Field
from typing import List, Optional


class UserFeatures(BaseModel):
    anomaly_rate:     float = Field(..., ge=0.0, le=1.0)
    max_failed:       int   = Field(..., ge=0)
    mean_failed:      float = Field(..., ge=0)
    max_data_mb:      float = Field(..., ge=0)
    off_hours_logins: int   = Field(..., ge=0)
    fail_burst:       int   = Field(..., ge=0, le=1)
    exfil_signal:     int   = Field(..., ge=0, le=1)


class ScoreRequest(UserFeatures):
    user: Optional[str] = None


class Contributor(BaseModel):
    feature: str
    shap: float


class ScoreResponse(BaseModel):
    user: Optional[str] = None
    risk_prob: float
    top_contributors: List[Contributor]


class BatchRequest(BaseModel):
    users: List[ScoreRequest]


class BatchResponse(BaseModel):
    results: List[ScoreResponse]
