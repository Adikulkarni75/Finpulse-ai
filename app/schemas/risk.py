import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class RiskAlertOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    product: str | None
    category: str | None
    alert_day: datetime
    method: str
    severity: str
    observed: float
    expected: float
    z_score: float | None
    pct_change: float | None
    baseline_days: int
    evidence: dict | None
    status: str
    created_at: datetime


class StatusUpdate(BaseModel):
    status: str