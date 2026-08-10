
import argparse
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from sklearn.metrics import ConfusionMatrixDisplay

p = argparse.ArgumentParser()
p.add_argument("-i", "--infile", required=True,
               help="confusion_matrix_test.csv (index=true class, cols=pred class)")
p.add_argument("-o", "--outfile", default="confusion_matrix.png")
p.add_argument("-t", "--title", default="Confusion Matrix - Random Forest (Test Set)")
a = p.parse_args()

# Read the saved confusion matrix CSV (first column = row labels)
cm_df = pd.read_csv(a.infile, index_col=0)
labels = list(cm_df.columns)
cm = cm_df.values

fig, ax = plt.subplots(figsize=(7, 6))
disp = ConfusionMatrixDisplay(confusion_matrix=cm, display_labels=labels)
disp.plot(ax=ax, cmap="Greens", values_format="d", colorbar=True)
ax.set_title(a.title, fontsize=12, fontweight="bold")
plt.xticks(rotation=35, ha="right")
plt.tight_layout()
plt.savefig(a.outfile, dpi=300, bbox_inches="tight")
print("Saved:", a.outfile)
