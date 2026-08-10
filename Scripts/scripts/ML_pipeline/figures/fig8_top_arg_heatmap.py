#!/usr/bin/env python3
"""Create a heatmap of the top Random Forest ARG predictors."""

import argparse
import json
from pathlib import Path

import joblib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns


parser = argparse.ArgumentParser(
    description=(
        "Create a heatmap showing the top Random Forest ARG "
        "predictors across sample classes."
    )
)

parser.add_argument(
    "--train",
    default="/home/eccc_gialy/shared/deeparg_train.tsv",
)

parser.add_argument(
    "--model",
    default=(
        "/home/eccc_gialy/shared/ml_results/stage2/"
        "RandomForest_best_estimator.joblib"
    ),
)

parser.add_argument(
    "--features",
    default=(
        "/home/eccc_gialy/shared/ml_results/stage2/"
        "feature_columns.json"
    ),
)

parser.add_argument(
    "--label-column",
    default="class",
)

parser.add_argument(
    "--top-n",
    type=int,
    default=20,
)

parser.add_argument(
    "--output-dir",
    default="/home/eccc_gialy/shared/ml_results/figures",
)

args = parser.parse_args()


# Set output paths
output_dir = Path(args.output_dir)
output_dir.mkdir(parents=True, exist_ok=True)

figure_path = output_dir / "fig8_top_arg_heatmap.png"
features_path = output_dir / "fig8_top_arg_features.csv"
values_path = output_dir / "fig8_top_arg_heatmap_values.csv"


# Load training data
train_df = pd.read_csv(args.train, sep="\t")


# Load ordered model features
with open(args.features, "r", encoding="utf-8") as handle:
    feature_names = json.load(handle)


# Load the fitted Random Forest
model = joblib.load(args.model)

if hasattr(model, "best_estimator_"):
    model = model.best_estimator_

if hasattr(model, "steps"):
    random_forest = model.steps[-1][1]
else:
    random_forest = model


# Create ranked feature-importance table
importance_table = pd.DataFrame(
    {
        "feature": feature_names,
        "rf_importance": random_forest.feature_importances_,
    }
)

importance_table = importance_table.sort_values(
    "rf_importance",
    ascending=False,
).reset_index(drop=True)

importance_table["global_rf_rank"] = (
    importance_table.index + 1
)


# Select and save the top features
top_n = min(args.top_n, len(importance_table))

top_feature_table = importance_table.head(top_n).copy()
top_features = top_feature_table["feature"].tolist()

top_feature_table.to_csv(
    features_path,
    index=False,
)


# Extract ARG abundances and class labels
X = train_df[feature_names].copy()

X = X.apply(
    pd.to_numeric,
    errors="coerce",
).fillna(0.0)

y = train_df[args.label_column].astype(str)


# Apply a feature-specific log10 transformation
X_log = pd.DataFrame(
    index=X.index,
    columns=X.columns,
    dtype=float,
)

for feature in feature_names:
    values = X[feature].clip(lower=0)
    positive_values = values[values > 0]

    if positive_values.empty:
        pseudocount = 1e-12
    else:
        pseudocount = positive_values.min() / 2

    X_log[feature] = np.log10(
        values + pseudocount
    )


# Standardize each ARG to a z-score
feature_means = X_log.mean(axis=0)

feature_sd = X_log.std(
    axis=0,
    ddof=0,
).replace(0, 1)

X_standardized = (
    X_log - feature_means
) / feature_sd


# Calculate mean standardized abundance by class
plot_data = X_standardized[top_features].copy()
plot_data[args.label_column] = y.values

heatmap_data = (
    plot_data
    .groupby(args.label_column, observed=True)
    .mean()
    .T
)

heatmap_data.to_csv(values_path)


# Create heatmap
sns.set_theme(style="white")

figure_height = max(
    6.5,
    top_n * 0.36,
)

fig, ax = plt.subplots(
    figsize=(10, figure_height)
)

sns.heatmap(
    heatmap_data,
    cmap="vlag",
    center=0,
    vmin=-2,
    vmax=2,
    annot=True,
    fmt=".1f",
    annot_kws={"size": 8},
    linewidths=0.5,
    linecolor="white",
    cbar_kws={
        "label": "Mean standardized log abundance",
        "pad": 0.02,
    },
    ax=ax,
)

ax.set_xticklabels(
    ax.get_xticklabels(),
    rotation=35,
    ha="right",
)

ax.set_yticklabels(
    ax.get_yticklabels(),
    rotation=0,
    fontsize=9,
)

ax.set_xlabel("Sample class")
ax.set_ylabel("ARG predictor")

ax.set_title(
    f"Relative Abundance of the Top {top_n} "
    "Random Forest Predictors",
    fontsize=14,
    fontweight="bold",
    pad=14,
)

plt.tight_layout()

fig.savefig(
    figure_path,
    dpi=300,
    bbox_inches="tight",
)

plt.close(fig)


# Print output summary
print("\nTop features included:")

print(
    top_feature_table[
        [
            "global_rf_rank",
            "feature",
            "rf_importance",
        ]
    ].to_string(index=False)
)

print(f"\nSaved figure: {figure_path}")
print(f"Saved heatmap values: {values_path}")
print(f"Saved feature list: {features_path}")