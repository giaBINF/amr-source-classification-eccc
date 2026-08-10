
import argparse
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

p = argparse.ArgumentParser()
p.add_argument("-i", "--infile", required=True,
               help="RandomForest_oof_classification_report.csv")
p.add_argument("-o", "--outfile", default="per_class_f1.png")
a = p.parse_args()

df = pd.read_csv(a.infile, index_col=0)
# Keep only the class rows (drop accuracy/macro avg/weighted avg)
drop = ["accuracy", "macro avg", "weighted avg"]
df = df[~df.index.isin(drop)]

x = np.arange(len(df))
width = 0.25
fig, ax = plt.subplots(figsize=(9, 5.5))
ax.bar(x-width, df["precision"], width, label="Precision", color="#1B5E20")
ax.bar(x,        df["recall"],    width, label="Recall",    color="#43A047")
ax.bar(x+width,  df["f1-score"],  width, label="F1-score",  color="#A5D6A7")
ax.set_xticks(x)
ax.set_xticklabels(df.index, rotation=20, ha="right", fontsize=10)
ax.set_ylabel("Score", fontsize=11)
ax.set_ylim(0, 1.08)
ax.set_title("Per-Class Performance (Random Forest, out-of-fold)",
             fontsize=12, fontweight="bold")
ax.legend(loc="lower right")
ax.grid(axis="y", alpha=0.3)
plt.tight_layout()
plt.savefig(a.outfile, dpi=300, bbox_inches="tight")
print("Saved:", a.outfile)
