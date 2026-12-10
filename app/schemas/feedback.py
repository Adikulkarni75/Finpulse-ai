import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class FeedbackOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    external_id: str | None
    message: str
    product: str | None
    channel: str | None
    transaction_ref: str | None
    status: str
    is_demo: bool
    created_at: datetime


class FeedbackPage(BaseModel):
    total: int
    page: int
    page_size: int
    items: list[FeedbackOut]


class ImportSummary(BaseModel):
    total_rows: int
    inserted: int
    duplicates: int
    rejected_count: int
    rejected_sample: list[dict]
    warnings: list[str]