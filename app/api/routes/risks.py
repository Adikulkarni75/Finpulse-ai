import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import RiskAlert
from app.db.session import get_db
from app.schemas.risk import RiskAlertOut, StatusUpdate
from app.services.risk_service import run_detection

router = APIRouter(prefix="/api/v1/risks", tags=["risks"])
ALLOWED_STATUS = {"new", "acknowledged", "reviewed"}


@router.get("", response_model=list[RiskAlertOut])
def list_alerts(status: str | None = None, db: Session = Depends(get_db)):
    q = select(RiskAlert).order_by(RiskAlert.alert_day.desc())
    if status:
        q = q.where(RiskAlert.status == status)
    return db.scalars(q).all()


@router.post("/detect")
def detect_now(db: Session = Depends(get_db)):
    return {"new_alerts": run_detection(db)}


@router.patch("/{alert_id}", response_model=RiskAlertOut)
def update_status(alert_id: uuid.UUID, body: StatusUpdate, db: Session = Depends(get_db)):
    if body.status not in ALLOWED_STATUS:
        raise HTTPException(status_code=422, detail=f"Status must be one of {sorted(ALLOWED_STATUS)}")
    alert = db.get(RiskAlert, alert_id)
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    alert.status = body.status
    db.commit()
    db.refresh(alert)
    return alert