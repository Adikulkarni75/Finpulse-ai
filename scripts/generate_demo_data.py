"""Generate ~1,500 fictional feedback records (fixed seed = reproducible).

All data is synthetic. Transaction references are fake and marked as demo.
The true_category column is the label the template was written for. It is
used ONLY to evaluate classifiers, never as an input to them.
"""
import csv
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path

SEED = 42
N_RECORDS = 1500
OUT_FILE = Path("data/sample/demo_feedback.csv")

random.seed(SEED)

TRUE_CATEGORY = {
    "failed_payment": "Failed Payment",
    "pending_txn": "Pending Transaction",
    "duplicate_debit": "Duplicate Debit",
    "refund_delay": "Refund Delay",
    "wallet_balance": "Wallet Balance Issue",
    "fastag": "FASTag Recharge Issue",
    "card_declined": "Card Declined",
    "merchant_settlement": "Merchant Settlement Issue",
    "app_issue": "App or Technical Issue",
    "positive": "Positive Feedback",
    "enquiry": "General Enquiry",
    "ambiguous": "Other",
}

# Each issue: product, category, several different ways of phrasing it
ISSUES = {
    "failed_payment": {
        "product": "UPI",
        "weight": 18,
        "messages": [
            "My payment failed but the money was deducted from my account.",
            "upi payment failed, amount debited, nothing received by the merchant",
            "Tried to pay my friend, it said failed but I see the debit in my bank. Please help!!",
            "Transaction failed twice today. Money gone from my account both times.",
            "Payment failed at checkout yet my balance reduced. What should I do?",
        ],
    },
    "pending_txn": {
        "product": "UPI",
        "weight": 14,
        "messages": [
            "My UPI transaction is stuck in pending since morning.",
            "Payment shows pending for 2 days now. Very frustrating.",
            "pending status on my transfer, not sure whether it went through",
            "Been waiting for a pending transaction to resolve, no update at all.",
        ],
    },
    "duplicate_debit": {
        "product": "UPI",
        "weight": 5,
        "messages": [
            "I was charged twice for a single payment.",
            "Duplicate debit! Same amount deducted two times for one order.",
            "Two identical deductions for one transfer, please check.",
        ],
    },
    "refund_delay": {
        "product": "Refunds",
        "weight": 12,
        "messages": [
            "I cancelled my order a week ago and still no refund.",
            "Refund not received yet. How long will it take?",
            "Where is my refund? Support told me to wait but it has been many days.",
            "refund status unclear, I need an update please",
        ],
    },
    "wallet_balance": {
        "product": "Wallet",
        "weight": 8,
        "messages": [
            "My wallet balance is showing less than what I loaded.",
            "Added money to wallet but balance did not update.",
            "Wallet balance looks wrong after my last transaction.",
        ],
    },
    "fastag": {
        "product": "FASTag",
        "weight": 9,
        "messages": [
            "FASTag recharge done but balance not reflecting.",
            "My FASTag was recharged yet the toll gate declined it.",
            "Toll was deducted twice on my FASTag today.",
            "fastag recharge still not showing after 3 hours",
        ],
    },
    "card_declined": {
        "product": "Card",
        "weight": 8,
        "messages": [
            "My card keeps getting declined for online payments.",
            "Card payment failed at checkout even though I have enough limit.",
            "Debit card declined 3 times today, very annoying.",
        ],
    },
    "merchant_settlement": {
        "product": "Merchant Payments",
        "weight": 6,
        "messages": [
            "Settlement for yesterday's sales has not arrived in my account.",
            "Customer says they paid but I do not see the payment confirmation.",
            "Merchant settlement delayed again this week.",
        ],
    },
    "app_issue": {
        "product": "Other",
        "weight": 6,
        "messages": [
            "The app keeps crashing when I open the payments tab.",
            "App is very slow after the latest update.",
            "Cannot log in, the app just shows a blank screen.",
        ],
    },
    "positive": {
        "product": "UPI",
        "weight": 10,
        "messages": [
            "Payment was instant, great experience!",
            "The app is working well and the refund came quickly. Thank you.",
            "Smooth and fast. Really happy with the service.",
            "Very easy to use, no issues so far.",
        ],
    },
    "enquiry": {
        "product": "Unknown",
        "weight": 4,
        "messages": [
            "How do I update my registered mobile number?",
            "What is the daily transaction limit?",
            "Can someone explain how refunds work?",
        ],
    },
    "ambiguous": {
        "product": "Unknown",
        "weight": 3,
        "messages": [
            "Not happy with this.",
            "Something went wrong again.",
            "Please fix this asap",
        ],
    },
}

CHANNELS = ["App Review", "Support Ticket", "Feedback Form", "Social Media", "Email"]
STATUSES = ["open", "in_progress", "resolved"]


def pick_issue():
    keys = list(ISSUES)
    weights = [ISSUES[k]["weight"] for k in keys]
    return random.choices(keys, weights=weights, k=1)[0]


def add_variation(text):
    """Make messages less uniform: casing, extras, a typo, etc."""
    r = random.random()
    if r < 0.15:
        text = text.lower()
    elif r < 0.25:
        text = text + " Please respond soon."
    elif r < 0.33:
        text = "Hi team, " + text
    elif r < 0.40:
        text = text.replace("payment", "paymnt")
    return text


def fake_txn_ref():
    return "DEMO-TXN-" + "".join(random.choices("0123456789ABCDEF", k=8))


def main():
    end = datetime(2026, 12, 1, tzinfo=timezone.utc)
    start = end - timedelta(days=60)
    spike_day = end - timedelta(days=5)  # illustrative UPI pending spike

    rows = []
    for i in range(1, N_RECORDS + 1):
        issue_key = pick_issue()
        issue = ISSUES[issue_key]
        ts = start + timedelta(seconds=random.randint(0, 60 * 24 * 3600))
        rows.append((ts, issue_key, issue))

    # Add an illustrative spike: extra pending-transaction complaints on one day
    for _ in range(120):
        ts = spike_day + timedelta(seconds=random.randint(0, 24 * 3600))
        rows.append((ts, "pending_txn", ISSUES["pending_txn"]))

    rows.sort(key=lambda r: r[0])

    OUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    with OUT_FILE.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["feedback_id", "created_at", "customer_message", "product",
                    "channel", "transaction_ref", "status", "true_category"])
        for n, (ts, key, issue) in enumerate(rows, start=1):
            msg = add_variation(random.choice(issue["messages"]))
            has_ref = key in {"failed_payment", "pending_txn", "duplicate_debit"} and random.random() < 0.4
            age_days = (end - ts).days
            status = "resolved" if (age_days > 7 and random.random() < 0.6) else random.choice(STATUSES[:2])
            w.writerow([
                f"DEMO-{n:05d}",
                ts.isoformat(),
                msg,
                issue["product"],
                random.choice(CHANNELS),
                fake_txn_ref() if has_ref else "",
                status,
                TRUE_CATEGORY[key],
            ])
    print(f"Wrote {len(rows)} fictional records to {OUT_FILE}")


if __name__ == "__main__":
    main()