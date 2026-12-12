from app.db.session import SessionLocal
from app.services.classification_service import classify_unclassified

with SessionLocal() as db:
    n = classify_unclassified(db)
print(f"Classified and saved {n} records.")