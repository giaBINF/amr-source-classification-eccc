
import argparse
import json
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import joblib

p = argparse.ArgumentParser()
p.add_argument("-m", "--model", required=True, help="RandomForest_best_estimator.joblib")
p.add_argument("-f", "--features", required=True, help="feature_columns.json")
p.add_argument("-o", "--outfile", default="feature_importance.png")
p.add_argument("-n", "--top_n", type=int, default=20)
a = p.parse_args()

# Load model pipeline and extract the RF step's feature importances
pipe = joblib.load(a.model)
# The classifier is the last step ('clf' or 'model'); grab feature_importances_
clf = pipe.steps[-1][1]
importances = clf.feature_importances_

with open(a.features) as fh:
    feature_names = json.load(fh)

imp_df = pd.DataFrame({"feature": feature_names, "importance": importances})
imp_df = imp_df.sort_values("importance", ascending=False).head(a.top_n)

fig, ax = plt.subplots(figsize=(8, 7))
ax.barh(imp_df["feature"][::-1], imp_df["importance"][::-1], color="#2E7D32")
ax.set_xlabel("Feature Importance (mean decrease in impurity)", fontsize=11)
ax.set_title(f"Top {a.top_n} ARGs Driving Source Classification (Random Forest)",
             fontsize=12, fontweight="bold")
ax.grid(axis="x", alpha=0.3)
plt.tight_layout()
plt.savefig(a.outfile, dpi=300, bbox_inches="tight")
print("Saved:", a.outfile)
print("\nTop 10 features:")
print(imp_df.head(10).to_string(index=False))
