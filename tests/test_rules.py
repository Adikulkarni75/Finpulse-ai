from app.ai.rules import classify


def test_failed_payment_with_debit_is_flagged_for_review():
    p = classify("My payment failed but the money was deducted from my account.", "UPI")
    assert p.category == "Failed Payment"
    assert p.sentiment == "Negative"
    assert p.requires_review is True
    assert p.reasons  # always explains itself


def test_positive_feedback_is_low_priority():
    p = classify("Payment was instant, great experience!", "UPI")
    assert p.category == "Positive Feedback"
    assert p.sentiment == "Positive"
    assert p.priority == "Low"


def test_duplicate_debit_is_high_priority():
    p = classify("I was charged twice for a single payment.", "UPI")
    assert p.category == "Duplicate Debit"
    assert p.priority == "High"


def test_vague_message_goes_to_human_review():
    p = classify("Not happy with this.", "Unknown")
    assert p.confidence < 0.60
    assert p.requires_review is True


def test_negative_does_not_automatically_mean_high_priority():
    p = classify("The app keeps crashing when I open the payments tab.", "Other")
    assert p.sentiment == "Negative"
    assert p.priority != "High"


def test_unknown_product_is_inferred_from_category():
    p = classify("FASTag recharge done but balance not reflecting.", "Unknown")
    assert p.product == "FASTag"