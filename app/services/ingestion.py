"""CSV import: map columns, validate rows, save valid ones, report the rest."""
import io
from dataclasses import dataclass, field
from datetime import timezone

import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Feedback

# Standard field name -> other column names we recognise automatically
COLUMN_ALIASES = {
    "external_id": ["feedback_id", "id", "ticket_id", "external_id"],
    "created_at": ["created_at", "date", "timestamp", "datetime"],
    "message": ["customer_message", "message", "text", "comment", "review"],
    "product": ["product"],
    "channel": ["channel", "source"],
    "transaction_ref": ["transaction_ref", "txn_ref", "transaction_id"],
    "status": ["status"],
}
MAX_ROWS = 50_000


@dataclass
class ImportResult:
    total_rows: int = 0
    valid_rows: int = 0
    inserted: int = 0
    duplicates: int = 0
    rejected: list = field(default_factory=list)  # (row_number, reason)
    warnings: list = field(default_factory=list)


def guess_mapping(columns: list[str]) -> dict[str, str]:
    """Match the file's columns to our standard fields by name."""
    lowered = {c.lower().strip(): c for c in columns}
    mapping = {}
    for standard, aliases in COLUMN_ALIASES.items():
        for alias in aliases:
            if alias in lowered:
                mapping[standard] = lowered[alias]
                break
    return mapping


def read_csv(raw: bytes) -> pd.DataFrame:
    if not raw or not raw.strip():
        raise ValueError("The file is empty.")
    try:
        df = pd.read_csv(io.BytesIO(raw), dtype=str, keep_default_na=False)
    except Exception as exc:
        raise ValueError(f"Could not read the CSV file: {exc}") from exc
    if df.empty:
        raise ValueError("The file has a header but no rows.")
    if len(df) > MAX_ROWS:
        raise ValueError(f"Too many rows ({len(df)}). Limit is {MAX_ROWS}.")
    return df


def import_dataframe(db: Session, df: pd.DataFrame, mapping: dict[str, str],
                     is_demo: bool = False) -> ImportResult:
    result = ImportResult(total_rows=len(df))

    if "message" not in mapping:
        raise ValueError("No column is mapped to the customer message.")
    if "created_at" not in mapping:
        result.warnings.append("No date column mapped; rows without dates are rejected.")

    get = lambda row, key: row[mapping[key]].strip() if key in mapping else ""

    # IDs already in the database, to detect duplicates
    existing = set(db.scalars(select(Feedback.external_id).where(Feedback.external_id.is_not(None))))
    seen_in_file = set()

    for idx, row in df.iterrows():
        row_number = idx + 2  # +1 for header, +1 because humans count from 1
        message = get(row, "message")
        if not message:
            result.rejected.append((row_number, "Missing customer message"))
            continue

        created = pd.to_datetime(get(row, "created_at"), errors="coerce", utc=True)
        if pd.isna(created):
            result.rejected.append((row_number, "Missing or invalid date"))
            continue

        external_id = get(row, "external_id") or None
        if external_id and (external_id in existing or external_id in seen_in_file):
            result.duplicates += 1
            continue
        if external_id:
            seen_in_file.add(external_id)

        result.valid_rows += 1
        db.add(Feedback(
            external_id=external_id,
            message=message,
            product=get(row, "product") or None,
            channel=get(row, "channel") or None,
            transaction_ref=get(row, "transaction_ref") or None,
            status=get(row, "status") or "open",
            is_demo=is_demo,
            created_at=created.to_pydatetime().astimezone(timezone.utc),
        ))
        result.inserted += 1

    db.commit()
    return result