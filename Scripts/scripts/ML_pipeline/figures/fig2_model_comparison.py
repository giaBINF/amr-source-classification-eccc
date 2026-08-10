import argparse
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

# ============================================================
# 1. COMMAND-LINE ARGUMENTS
# ============================================================

parser = argparse.ArgumentParser()

parser.add_argument(
    "-i",
    "--infile",
    required=True,
    help="Path to cv_model_summary.csv"
)

parser.add_argument(
    "-o",
    "--outfile",
    default="model_comparison.png",
    help="Output image path"
)

args = parser.parse_args()


# ============================================================
# 2. LOAD DATA
# ============================================================

df = pd.read_csv(args.infile)

metrics = {
    "Balanced Accuracy": {
        "mean": "cv_balanced_accuracy_mean",
        "std": "cv_balanced_accuracy_std",
    },
    "Macro F1": {
        "mean": "cv_macro_f1_mean",
        "std": "cv_macro_f1_std",
    },
    "MCC": {
        "mean": "cv_mcc_mean",
        "std": "cv_mcc_std",
    },
}

required_columns = ["model"]

for metric_info in metrics.values():
    required_columns.extend([
        metric_info["mean"],
        metric_info["std"],
    ])

missing_columns = [
    column
    for column in required_columns
    if column not in df.columns
]

if missing_columns:
    raise ValueError(
        "The following required columns are missing:\n"
        + "\n".join(missing_columns)
        + "\n\nAvailable columns are:\n"
        + "\n".join(df.columns)
    )


# ============================================================
# 3. PLOT SETTINGS
# ============================================================

models = df["model"].tolist()

x = np.arange(len(models))
width = 0.25

colors = [
    "#2E7D32",
    "#66BB6A",
    "#A5D6A7",
]

fig, ax = plt.subplots(
    figsize=(8, 5.5)
)


# ============================================================
# 4. DRAW BARS AND ERROR BARS
# ============================================================

for i, (label, columns) in enumerate(metrics.items()):

    means = df[columns["mean"]].to_numpy()
    standard_deviations = df[columns["std"]].to_numpy()

    positions = x + i * width

    ax.bar(
        positions,
        means,
        width,
        yerr=standard_deviations,
        capsize=4,
        label=label,
        color=colors[i],
        edgecolor="white",
        error_kw={
            "elinewidth": 1.2,
            "capthick": 1.2,
        },
    )

    # Add the mean score above each error bar.
    for position, mean, standard_deviation in zip(
        positions,
        means,
        standard_deviations,
    ):
        ax.text(
            position,
            mean + standard_deviation + 0.012,
            f"{mean:.3f}",
            ha="center",
            va="bottom",
            fontsize=8,
        )


# ============================================================
# 5. AXIS LABELS AND FORMATTING
# ============================================================

ax.set_xticks(
    x + width
)

ax.set_xticklabels(
    models,
    fontsize=11
)

ax.set_ylabel(
    "Cross-validation score",
    fontsize=11
)

ax.set_ylim(
    0,
    1.08
)

ax.set_title(
    "Model Performance Comparison",
    fontsize=12,
    fontweight="bold",
    pad=28
)

# Subtitle explaining the bars and error bars.
ax.text(
    0.5,
    1.01,
    "Bars show mean 5-fold CV performance; error bars represent ±1 SD",
    transform=ax.transAxes,
    ha="center",
    va="bottom",
    fontsize=9
)

ax.legend(
    loc="lower right",
    frameon=True
)

ax.grid(
    axis="y",
    alpha=0.3
)

ax.set_axisbelow(
    True
)


# ============================================================
# 6. SAVE FIGURE
# ============================================================

plt.tight_layout(
    rect=[0, 0, 1, 0.95]
)

plt.savefig(
    args.outfile,
    dpi=300,
    bbox_inches="tight"
)

print(
    "Saved:",
    args.outfile
)