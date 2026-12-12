"""Measure the rule-based classifier against the template labels.

IMPORTANT: this data is synthetic and template-generated. These numbers show
how well the rules handle OUR templates. They do not predict performance on
real customer messages.
"""
import pandas as pd
from sklearn.metrics import classification_report, f1_score

from app.ai.rules import classify

df = pd.read_csv("data/sample/demo_feedback.csv")
preds = [classify(m, p) for m, p in zip(df.customer_message, df["product"])]
df["predicted"] = [p.category for p in preds]

accuracy = (df.predicted == df.true_category).mean()
macro_f1 = f1_score(df.true_category, df.predicted, average="macro", zero_division=0)

print(f"Rows: {len(df)}")
print(f"Accuracy: {accuracy:.3f}")
print(f"Macro-F1: {macro_f1:.3f}")
print()
print(classification_report(df.true_category, df.predicted, zero_division=0))

errors = df[df.predicted != df.true_category]
print("Most common mistakes (true -> predicted):")
print(errors.groupby(["true_category", "predicted"]).size()
      .sort_values(ascending=False).head(8))
print()
print("Example mistakes:")
print(errors[["customer_message", "true_category", "predicted"]]
      .drop_duplicates("customer_message").head(8).to_string(index=False))