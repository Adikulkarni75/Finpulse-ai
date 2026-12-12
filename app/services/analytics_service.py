"""Dashboard numbers, computed from stored data only."""
from datetime import date

from sqlalchemy import and_, case, func, select
from sqlalchemy.orm import Session

from app.db.models import Classification, Feedback
from app.schemas.analytics import CountItem, Overview, TrendPoint


def _filters(product, channel, status, sentiment, category, priority, date_from, date_to):
    conds = []
    if product:
        conds.append(Feedback.product == product)
    if channel:
        conds.append(Feedback.channel == channel)
    if status:
        conds.append(Feedback.status == status)
    if sentiment:
        conds.append(Classification.sentiment == sentiment)
    if category:
        conds.append(Classification.category == category)
    if priority:
        conds.append(Classification.priority == priority)
    if date_from:
        conds.append(func.date(Feedback.created_at) >= date_from)
    if date_to:
        conds.append(func.date(Feedback.created_at) <= date_to)
    return conds


def _group(db: Session, column, conds) -> list[CountItem]:
    q = (
        select(column, func.count())
        .select_from(Feedback)
        .outerjoin(Classification, Classification.feedback_id == Feedback.id)
        .where(and_(*conds) if conds else True)
        .group_by(column)
        .order_by(func.count().desc())
    )
    return [CountItem(label=str(k or "Unknown"), count=n) for k, n in db.execute(q).all()]


def get_overview(db: Session, product: str | None = None, channel: str | None = None,
                 status: str | None = None, sentiment: str | None = None,
                 category: str | None = None, priority: str | None = None,
                 date_from: date | None = None, date_to: date | None = None) -> Overview:
    conds = _filters(product, channel, status, sentiment, category, priority, date_from, date_to)
    where = and_(*conds) if conds else True

    base = (
        select(
            func.count(),
            func.sum(case((Classification.sentiment == "Negative", 1), else_=0)),
            func.sum(case((Classification.priority == "High", 1), else_=0)),
            func.sum(case((Feedback.status != "resolved", 1), else_=0)),
            func.sum(case((Classification.requires_review.is_(True), 1), else_=0)),
        )
        .select_from(Feedback)
        .outerjoin(Classification, Classification.feedback_id == Feedback.id)
        .where(where)
    )
    total, neg, high, unresolved, review = [int(v or 0) for v in db.execute(base).one()]

    day = func.date(Feedback.created_at)
    trend_q = (
        select(day, func.count(),
               func.sum(case((Classification.sentiment == "Negative", 1), else_=0)))
        .select_from(Feedback)
        .outerjoin(Classification, Classification.feedback_id == Feedback.id)
        .where(where)
        .group_by(day)
        .order_by(day)
    )
    trend = [TrendPoint(day=str(d), total=int(t), negative=int(n or 0))
             for d, t, n in db.execute(trend_q).all()]

    return Overview(
        total=total,
        negative_pct=round(100 * neg / total, 1) if total else 0.0,
        high_priority=high,
        unresolved=unresolved,
        needs_review=review,
        by_product=_group(db, Feedback.product, conds),
        by_category=_group(db, Classification.category, conds),
        by_sentiment=_group(db, Classification.sentiment, conds),
        by_channel=_group(db, Feedback.channel, conds),
        trend=trend,
    )