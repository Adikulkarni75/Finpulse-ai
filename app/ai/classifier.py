"""Combined classifier: ML model for category, rules for sentiment/priority."""
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import joblib

from app.ai.rules import classify as rules_classify
from app.core.config import settings

MODEL_VERSION = "tfidf-logreg-v1+rules-v2"


@dataclass
class Result:
    category: str
    sentiment: str
    priority: str
    confidence: float
    requires_review: bool
    model_version: str


@lru_cache(maxsize=1)
def _load_model():
    path = Path(settings.model_path)
    if not path.exists():
        return None
    return joblib.load(path)


def classify_messages(messages: list[str], products: list[str | None]) -> list[Result]:
    """Classify many messages at once (one model call for the whole batch)."""
    model = _load_model()
    rule_results = [rules_classify(m, p) for m, p in zip(messages, products)]

    if model is None:
        # No trained model available: fall back to rules, honestly labelled.
        return [
            Result(r.category, r.sentiment, r.priority, r.confidence,
                   r.requires_review, "rules-v2")
            for r in rule_results
        ]

    proba = model.predict_proba(messages)
    classes = model.classes_
    results = []
    for r, row in zip(rule_results, proba):
        best = int(row.argmax())
        confidence = float(row[best])
        requires_review = (
            confidence < settings.review_confidence_threshold
            or r.priority == "High"
            or r.requires_review and r.priority in ("High", "Medium") and "Failed" in classes[best]
        )
        results.append(Result(
            category=str(classes[best]),
            sentiment=r.sentiment,
            priority=r.priority,
            confidence=round(confidence, 4),
            requires_review=bool(requires_review),
            model_version=MODEL_VERSION,
        ))
    return results