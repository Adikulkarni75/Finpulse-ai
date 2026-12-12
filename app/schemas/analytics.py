from pydantic import BaseModel


class CountItem(BaseModel):
    label: str
    count: int


class TrendPoint(BaseModel):
    day: str
    total: int
    negative: int


class Overview(BaseModel):
    total: int
    negative_pct: float
    high_priority: int
    unresolved: int
    needs_review: int
    by_product: list[CountItem]
    by_category: list[CountItem]
    by_sentiment: list[CountItem]
    by_channel: list[CountItem]
    trend: list[TrendPoint]