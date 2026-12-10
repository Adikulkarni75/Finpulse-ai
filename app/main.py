import os

import psycopg
from dotenv import load_dotenv
from fastapi import FastAPI

load_dotenv()

app = FastAPI(
    title="FinPulse AI",
    version="0.1.0",
    description="AI-powered fintech ORM platform (demo project, fictional data only).",
)


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "service": "finpulse-ai"}


@app.get("/health/db")
def health_db() -> dict:
    try:
        with psycopg.connect(os.environ["DATABASE_URL"], connect_timeout=3) as conn:
            version = conn.execute("SELECT version()").fetchone()[0]
            has_vector = conn.execute(
                "SELECT count(*) FROM pg_extension WHERE extname = 'vector'"
            ).fetchone()[0]
        return {"status": "ok", "pgvector": bool(has_vector), "postgres": version[:30]}
    except Exception:
        return {"status": "error", "detail": "Database unreachable"}