"""Train a TF-IDF + logistic regression category classifier.

Trained on the synthetic template data, evaluated ONLY on the hand-written
set so we measure generalisation to unseen wording.
"""
from pathlib import Path

import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score
from sklearn.pipeline import make_pipeline

from app.ai.rules import classify

MODEL_PATH = Path("models/category_model.joblib")

train = pd.read_csv("data/sample/demo_feedback.csv")
test = pd.read_csv("data/sample/handwritten_eval.csv")

model = make_pipeline(
    TfidfVectorizer(lowercase=True, ngram_range=(1, 2), min_df=1, sublinear_tf=True),
    LogisticRegression(max_iter=2000, class_weight="balanced"),
)
model.fit(train.customer_message, train.true_category)

# --- Model alone ---
test["model_pred"] = model.predict(test.message)
proba = model.predict_proba(test.message)
test["model_conf"] = proba.max(axis=1)

# --- Rules alone ---
test["rules_pred"] = [classify(m).category for m in test.message]

# --- Hybrid: use the model when confident, otherwise fall back to the rules,
#     and if the rules know nothing either, label it 'Other' for human review ---
THRESHOLD = 0.35


def hybrid(row):
    if row.model_conf >= THRESHOLD:
        return row.model_pred
    return row.rules_pred


test["hybrid_pred"] = test.apply(hybrid, axis=1)


def report(name, col):
    acc = (test[col] == test.true_category).mean()
    f1 = f1_score(test.true_category, test[col], average="macro", zero_division=0)
    print(f"{name:<12} accuracy {acc:.3f}   macro-F1 {f1:.3f}")


print(f"Test rows (hand-written): {len(test)}")
report("Rules", "rules_pred")
report("Model", "model_pred")
report("Hybrid", "hybrid_pred")

print()
print("Model mistakes:")
errs = test[test.model_pred != test.true_category]
print(errs[["message", "true_category", "model_pred", "model_conf"]]
      .round(2).to_string(index=False))

MODEL_PATH.parent.mkdir(exist_ok=True)
joblib.dump(model, MODEL_PATH)
print(f"\nSaved model to {MODEL_PATH}")