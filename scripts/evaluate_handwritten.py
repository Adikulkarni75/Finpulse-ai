"""Evaluate the rules on hand-written messages they were NOT tuned on."""
import pandas as pd
from sklearn.metrics import f1_score

from app.ai.rules import classify

df = pd.read_csv("data/sample/handwritten_eval.csv")
df["predicted"] = [classify(m).category for m in df.message]

accuracy = (df.predicted == df.true_category).mean()
macro_f1 = f1_score(df.true_category, df.predicted, average="macro", zero_division=0)

print(f"Rows: {len(df)}")
print(f"Accuracy: {accuracy:.3f}")
print(f"Macro-F1: {macro_f1:.3f}")
print()
print("Mistakes:")
errors = df[df.predicted != df.true_category]
print(errors[["message", "true_category", "predicted"]].to_string(index=False))