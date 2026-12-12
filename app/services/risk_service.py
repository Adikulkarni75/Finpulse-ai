"""Risk engine: rolling-baseline z-scores with minimum-volume rules.

An alert means an unusual FEEDBACK pattern. It does not prove a system failure.
"""
from datetime import timezone

import pandas as pd
from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.db.models import Classification, Feedback, RiskAlert

BASELINE_DAYS = 14        # how many previous days form the baseline
MIN_HISTORY_DAYS = 7      # need at least this much history
MIN_OBSERVED = 15         # ignore tiny volumes
MIN_Z = 3.0               # how unusual (in standard deviations)
MIN_STD = 1.0             # avoids divide-by-near-zero on flat series
HIGH_Z = 6.0


def _severity(z: float) -> str:
    return "high" if z >= HIGH_Z else "medium"


def detect(daily: pd.Series, product, category) -> list[dict]:
    """daily: counts indexed by date, with zero-filled gaps."""
    alerts = []
    values = daily.sort_index()
    for i in range(MIN_HISTORY_DAYS, len(values)):
        window = values.iloc[max(0, i - BASELINE_DAYS):i]
        mean, std = float(window.mean()), max(float(window.std(ddof=0)), MIN_STD)
        observed = float(values.iloc[i])
        z = (observed - mean) / std
        if observed >= MIN_OBSERVED and z >= MIN_Z and observed > mean:
            alerts.append({
                "product": product, "category": category,
                "alert_day": values.index[i], "observed": observed,
                "expected": round(mean, 1), "z_score": round(z, 2),
                "pct_change": round(100 * (observed - mean) / mean, 1) if mean else None,
                "baseline_days": len(window),
            })
    return alerts


def run_detection(db: Session) -> int:
    """Detect alerts, save new ones, and return how many were newly created."""
    day = func.date(Feedback.created_at)
    q = (
        select(day, Feedback.product, Classification.category, func.count())
        .join(Classification, Classification.feedback_id == Feedback.id)
        .group_by(day, Feedback.product, Classification.category)
    )
    df = pd.DataFrame(db.execute(q).all(), columns=["day", "product", "category", "n"])
    if df.empty:
        return 0
    df["day"] = pd.to_datetime(df["day"])
    full_range = pd.date_range(df["day"].min(), df["day"].max(), freq="D")

    found = []
    for (product, category), g in df.groupby(["product", "category"]):
        series = g.set_index("day")["n"].reindex(full_range, fill_value=0)
        found += detect(series, product, category)

    saved = 0
    for a in found:
        sample = db.execute(
            select(Feedback.external_id, Feedback.message)
            .join(Classification, Classification.feedback_id == Feedback.id)
            .where(Feedback.product == a["product"],
                   Classification.category == a["category"],
                   func.date(Feedback.created_at) == a["alert_day"].date())
            .limit(5)
        ).all()
        stmt = insert(RiskAlert).values(
            product=a["product"], category=a["category"],
            alert_day=a["alert_day"].tz_localize(timezone.utc).to_pydatetime(),
            method="rolling_zscore", severity=_severity(a["z_score"]),
            observed=a["observed"], expected=a["expected"], z_score=a["z_score"],
            pct_change=a["pct_change"], baseline_days=a["baseline_days"],
            evidence={"sample_records": [{"id": i, "message": m} for i, m in sample]},
        ).on_conflict_do_nothing(constraint="uq_alert_identity")
        result = db.execute(stmt)
        saved += max(result.rowcount, 0)
    db.commit()
    return saved