from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.analytics import Overview
from app.services.analytics_service import get_overview

router = APIRouter(prefix="/api/v1/analytics", tags=["analytics"])


@router.get("/overview", response_model=Overview)
def overview(
    product: str | None = None,
    channel: str | None = None,
    status: str | None = None,
    sentiment: str | None = None,
    category: str | None = None,
    priority: str | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    db: Session = Depends(get_db),
):
    return get_overview(db, product, channel, status, sentiment, category,
                        priority, date_from, date_to)