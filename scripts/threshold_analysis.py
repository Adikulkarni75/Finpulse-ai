"""For each confidence threshold: how much does the model auto-handle,
how accurate is that part, and how much goes to human review?"""
import joblib
import pandas as pd

model = joblib.load("models/category_model.joblib")
test = pd.read_csv("data/sample/handwritten_eval.csv")

proba = model.predict_proba(test.message)
test["pred"] = model.predict(test.message)
test["conf"] = proba.max(axis=1)
test["correct"] = test.pred == test.true_category

print(f"{'threshold':>9} {'auto-handled':>13} {'accuracy of auto':>17} {'to human review':>16}")
for t in [0.10, 0.15, 0.20, 0.25, 0.30, 0.35, 0.40, 0.50]:
    auto = test[test.conf >= t]
    share = len(auto) / len(test)
    acc = auto.correct.mean() if len(auto) else float("nan")
    print(f"{t:>9.2f} {share:>12.0%} {acc:>17.3f} {1 - share:>15.0%}")

print()
print("Confidence of correct predictions:  median", round(test[test.correct].conf.median(), 3))
print("Confidence of wrong predictions:    median", round(test[~test.correct].conf.median(), 3))