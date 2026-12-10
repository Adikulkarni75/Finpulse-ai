from datetime import date

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.db.models import Feedback
from app.db.session import get_db
from app.schemas.feedback import FeedbackOut, FeedbackPage, ImportSummary
from app.services.ingestion import guess_mapping, import_dataframe, read_csv

router = APIRouter(prefix="/api/v1/feedback", tags=["feedback"])

MAX_UPLOAD_BYTES = 5 * 1024 * 1024  # 5 MB


@router.get("", response_model=FeedbackPage)
def list_feedback(
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
    product: str | None = None,
    channel: str | None = None,
    status: str | None = None,
    search: str | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    db: Session = Depends(get_db),
):
    query = select(Feedback)
    if product:
        query = query.where(Feedback.product == product)
    if channel:
        query = query.where(Feedback.channel == channel)
    if status:
        query = query.where(Feedback.status == status)
    if search:
        like = f"%{search}%"
        query = query.where(or_(Feedback.message.ilike(like), Feedback.external_id.ilike(like)))
    if date_from:
        query = query.where(func.date(Feedback.created_at) >= date_from)
    if date_to:
        query = query.where(func.date(Feedback.created_at) <= date_to)

    total = db.scalar(select(func.count()).select_from(query.subquery()))
    items = db.scalars(
        query.order_by(Feedback.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return FeedbackPage(total=total, page=page, page_size=page_size, items=items)


@router.get("/filters")
def filter_options(db: Session = Depends(get_db)):
    """Distinct values for the filter dropdowns."""
    def distinct(col):
        return [v for v in db.scalars(select(col).distinct().order_by(col)) if v]

    return {
        "products": distinct(Feedback.product),
        "channels": distinct(Feedback.channel),
        "statuses": distinct(Feedback.status),
    }


@router.post("/import", response_model=ImportSummary)
async def import_feedback(file: UploadFile = File(...), db: Session = Depends(get_db)):
    if not (file.filename or "").lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Please upload a .csv file.")
    raw = await file.read()
    if len(raw) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="File too large (limit 5 MB).")
    try:
        df = read_csv(raw)
        mapping = guess_mapping(list(df.columns))
        result = import_dataframe(db, df, mapping)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return ImportSummary(
        total_rows=result.total_rows,
        inserted=result.inserted,
        duplicates=result.duplicates,
        rejected_count=len(result.rejected),
        rejected_sample=[{"row": r, "reason": why} for r, why in result.rejected[:20]],
        warnings=result.warnings,
    )