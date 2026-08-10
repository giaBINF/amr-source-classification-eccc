
import argparse
import matplotlib.pyplot as plt

p = argparse.ArgumentParser()
p.add_argument("-o", "--outfile", default="class_distribution.png")
a = p.parse_args()

# Full dataset counts (from your project)
classes = ["WWTP", "Domestic", "Natural_environment", "Human", "Wild"]
counts  = [119, 113, 103, 65, 46]
colors  = ["#1B5E20", "#2E7D32", "#43A047", "#66BB6A", "#A5D6A7"]

fig, ax = plt.subplots(figsize=(8, 5))
bars = ax.bar(classes, counts, color=colors, edgecolor="white")
ax.set_ylabel("Number of samples", fontsize=11)
ax.set_title("Dataset Composition by Source Class (n = 446)",
             fontsize=12, fontweight="bold")
ax.bar_label(bars, fontsize=11, fontweight="bold", padding=3)
ax.set_ylim(0, max(counts)*1.15)
plt.xticks(rotation=20, ha="right")
ax.grid(axis="y", alpha=0.3)
plt.tight_layout()
plt.savefig(a.outfile, dpi=300, bbox_inches="tight")
print("Saved:", a.outfile)
