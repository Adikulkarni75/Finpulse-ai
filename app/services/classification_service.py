"""Classify stored feedback and save predictions (safe to re-run)."""
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai.classifier import classify_messages
from app.db.models import Classification, Feedback

BATCH = 200


def classify_unclassified(db: Session, limit: int | None = None) -> int:
    """Classify feedback that has no prediction yet. Returns how many were saved."""
    query = (
        select(Feedback)
        .outerjoin(Classification, Classification.feedback_id == Feedback.id)
        .where(Classification.id.is_(None))
        .order_by(Feedback.created_at)
    )
    if limit:
        query = query.limit(limit)
    rows = db.scalars(query).all()

    saved = 0
    for i in range(0, len(rows), BATCH):
        chunk = rows[i:i + BATCH]
        results = classify_messages([f.message for f in chunk], [f.product for f in chunk])
        for fb, res in zip(chunk, results):
            db.add(Classification(
                feedback_id=fb.id,
                category=res.category,
                sentiment=res.sentiment,
                priority=res.priority,
                confidence=res.confidence,
                requires_review=res.requires_review,
                model_version=res.model_version,
            ))
            saved += 1
        db.commit()
    return saved