"""Load the demo CSV into the database (safe to run twice)."""
import pandas as pd

from app.db.session import SessionLocal
from app.services.ingestion import guess_mapping, import_dataframe, read_csv

with open("data/sample/demo_feedback.csv", "rb") as f:
    df = read_csv(f.read())

mapping = guess_mapping(list(df.columns))
print("Column mapping:", mapping)

with SessionLocal() as db:
    result = import_dataframe(db, df, mapping, is_demo=True)

print(f"Total rows:  {result.total_rows}")
print(f"Inserted:    {result.inserted}")
print(f"Duplicates:  {result.duplicates}")
print(f"Rejected:    {len(result.rejected)}")