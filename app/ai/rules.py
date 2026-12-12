"""Transparent rule-based classifier (baseline).

Every prediction comes with the reasons that produced it.
These are PREDICTIONS, not verified facts about the customer or transaction.
"""
import re
from dataclasses import dataclass, field

MODEL_VERSION = "rules-v1"

# Ordered: the FIRST matching category wins, so specific rules come first.
CATEGORY_RULES = [
    ("Duplicate Debit", ["charged twice", "deducted two times", "two identical deductions",
                         "duplicate debit", "deducted twice", "toll was deducted twice"]),
    ("FASTag Recharge Issue", ["fastag"]),
    ("Merchant Settlement Issue", ["settlement", "payment confirmation"]),
    ("Card Declined", ["card"]),
    ("Wallet Balance Issue", ["wallet"]),
    ("Refund Delay", ["refund"]),
    ("Pending Transaction", ["pending"]),
    ("Failed Payment", ["failed", "deducted", "debited", "transaction failed"]),
    ("App or Technical Issue", ["crash", "slow", "log in", "blank screen", "app keeps"]),
    ("Positive Feedback", ["great", "happy", "smooth", "well", "easy to use", "thank", "instant"]),
    ("General Enquiry", ["how do i", "what is", "can someone explain", "how long"]),
]

CATEGORY_TO_PRODUCT = {
    "Duplicate Debit": "UPI", "Pending Transaction": "UPI", "Failed Payment": "UPI",
    "FASTag Recharge Issue": "FASTag", "Merchant Settlement Issue": "Merchant Payments",
    "Card Declined": "Card", "Wallet Balance Issue": "Wallet", "Refund Delay": "Refunds",
}

NEGATIVE_WORDS = ["failed", "not ", "no refund", "frustrating", "annoying", "wrong", "crash",
                  "slow", "declined", "delayed", "twice", "stuck", "still", "unhappy", "gone",
                  "cannot", "problem", "fix", "waiting", "not happy"]
POSITIVE_WORDS = ["great", "happy", "smooth", "easy", "thank", "instant", "well", "fast", "quickly"]

# Money may have moved -> more serious
FINANCIAL_IMPACT = ["deducted", "debited", "charged", "money gone", "balance reduced",
                    "twice", "debit"]
URGENCY_WORDS = ["asap", "urgent", "immediately", "respond soon", "escalate", "again"]
REPEAT_WORDS = ["contacted support", "second time", "third time", "twice today", "again"]

NEGATORS = {"not", "no", "never", "isn't", "wasn't", "don't", "didn't", "cannot", "can't", "hardly"}


@dataclass
class Prediction:
    category: str
    product: str
    sentiment: str
    priority: str
    confidence: float
    requires_review: bool
    reasons: list = field(default_factory=list)


def _has(text: str, words: list[str]) -> list[str]:
    return [w for w in words if w in text]


def _negated(text: str, word: str) -> bool:
    """True if `word` appears within two words after a negator, e.g. 'not happy'."""
    start = text.find(word)
    while start != -1:
        previous_words = text[:start].split()[-2:]
        if any(w.strip(",.!?;:") in NEGATORS for w in previous_words):
            return True
        start = text.find(word, start + 1)
    return False


def classify(message: str, stated_product: str | None = None) -> Prediction:
    text = re.sub(r"\s+", " ", message.lower()).strip()
    reasons: list[str] = []

    # ---- Category ----
    category, matched = "Other", []
    for name, keywords in CATEGORY_RULES:
        hits = _has(text, keywords)
        if name == "Positive Feedback":
            # "not happy" must not count as positive feedback
            hits = [h for h in hits if not _negated(text, h)]
        if hits:
            category, matched = name, hits
            break
    if matched:
        reasons.append(f"Category '{category}' because message contains {matched}")
    else:
        reasons.append("No category keyword matched")

    # ---- Product: trust the stated product unless it is missing/unknown ----
    if stated_product and stated_product not in ("Unknown", "Other"):
        product = stated_product
    else:
        product = CATEGORY_TO_PRODUCT.get(category, "Unknown")

    # ---- Sentiment (separate from priority) ----
    neg = _has(text, NEGATIVE_WORDS)
    all_pos = _has(text, POSITIVE_WORDS)
    pos = [w for w in all_pos if not _negated(text, w)]
    if len(pos) < len(all_pos):
        neg.append("negated positive word")

    if category == "Positive Feedback" and not neg:
        sentiment = "Positive"
    elif neg and pos:
        sentiment = "Mixed"
    elif neg:
        sentiment = "Negative"
    elif pos:
        sentiment = "Positive"
    else:
        sentiment = "Neutral"
    reasons.append(f"Sentiment '{sentiment}' (negative cues {neg}, positive cues {pos})")

    # ---- Priority: business rules, NOT sentiment alone ----
    money = _has(text, FINANCIAL_IMPACT)
    urgent = _has(text, URGENCY_WORDS)
    repeat = _has(text, REPEAT_WORDS)
    if category in ("Positive Feedback", "General Enquiry"):
        priority = "Low" if category == "Positive Feedback" else "Normal"
    elif money and (urgent or repeat or category == "Duplicate Debit"):
        priority = "High"
    elif money or category in ("Pending Transaction", "Merchant Settlement Issue", "Refund Delay"):
        priority = "Medium"
    else:
        priority = "Normal"
    reasons.append(f"Priority '{priority}' (financial cues {money}, urgency {urgent}, repeat {repeat})")

    # ---- Confidence and human review ----
    if category == "Other":
        confidence = 0.30
    elif len(text.split()) < 4:
        confidence = 0.40  # very short = ambiguous
    else:
        confidence = 0.85 if len(matched) > 1 else 0.75
    requires_review = (
        confidence < 0.60
        or priority == "High"
        or bool(money and category == "Failed Payment")
    )
    if requires_review:
        reasons.append("Flagged for human review (low confidence or financial impact)")

    return Prediction(category, product, sentiment, priority, confidence,
                      requires_review, reasons)