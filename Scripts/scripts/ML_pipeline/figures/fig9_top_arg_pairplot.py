#!/usr/bin/env python3
"""Create a pair plot using the top Random Forest ARG features."""

import argparse
import json
from pathlib import Path

import joblib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns


parser = argparse.ArgumentParser(
    description="Create a pair plot of top Random Forest ARG features."
)

parser.add_argument(
    "--data",
    default="/home/eccc_gialy/shared/deeparg_train.tsv",
    help="Training data TSV file.",
)

parser.add_argument(
    "--model",
    default=(
        "/home/eccc_gialy/shared/ml_results/stage2/"
        "RandomForest_best_estimator.joblib"
    ),
    help="Saved Random Forest model.",
)

parser.add_argument(
    "--features-json",
    default=(
        "/home/eccc_gialy/shared/ml_results/stage2/"
        "feature_columns.json"
    ),
    help="JSON file containing model feature columns.",
)

parser.add_argument(
    "--label-column",
    default="class",
    help="Column containing the consolidated sample classes.",
)

parser.add_argument(
    "--top-n",
    type=int,
    default=4,
    help="Number of top Random Forest features to plot.",
)

parser.add_argument(
    "--manual-features",
    nargs="+",
    default=None,
    help="Feature names to use instead of automatic RF selection.",
)

parser.add_argument(
    "--output-dir",
    default="/home/eccc_gialy/shared/ml_results/figures",
    help="Directory for figure and table outputs.",
)

args = parser.parse_args()


# Set output paths
output_dir = Path(args.output_dir)
output_dir.mkdir(parents=True, exist_ok=True)

plot_path = output_dir / "fig9_top_arg_pairplot.png"
feature_path = output_dir / "fig9_pairplot_features.csv"
data_path = output_dir / "fig9_pairplot_data.tsv"


# Load training data
df = pd.read_csv(args.data, sep="\t")


# Load model
model = joblib.load(args.model)

if hasattr(model, "best_estimator_"):
    model = model.best_estimator_

if hasattr(model, "steps"):
    rf = model.steps[-1][1]
else:
    rf = model


# Load model feature names
with open(args.features_json, "r", encoding="utf-8") as handle:
    feature_columns = json.load(handle)


# Rank features using Random Forest feature importance
importance_df = pd.DataFrame(
    {
        "feature": feature_columns,
        "importance": rf.feature_importances_,
    }
)

importance_df = importance_df.sort_values(
    "importance",
    ascending=False,
).reset_index(drop=True)

importance_df["rf_rank"] = importance_df.index + 1


# Select pair-plot features
if args.manual_features:
    pair_features = args.manual_features
    selection_method = "manual"
else:
    pair_features = (
        importance_df
        .head(args.top_n)["feature"]
        .tolist()
    )
    selection_method = "top_random_forest"


# Save selected feature information
selected_features = pd.DataFrame(
    {
        "pairplot_order": range(1, len(pair_features) + 1),
        "feature": pair_features,
    }
)

selected_features = selected_features.merge(
    importance_df,
    on="feature",
    how="left",
)

selected_features["selection_method"] = selection_method

selected_features.to_csv(
    feature_path,
    index=False,
)


# Prepare pair-plot data
plot_df = df[
    pair_features + [args.label_column]
].copy()

plot_df[pair_features] = plot_df[
    pair_features
].apply(
    pd.to_numeric,
    errors="coerce",
)

# Zero abundance means the ARG was not detected
plot_df[pair_features] = plot_df[
    pair_features
].replace(0, np.nan)

# Log-transform non-zero normalized abundances
plot_df[pair_features] = np.log10(
    plot_df[pair_features]
)

plot_df.to_csv(
    data_path,
    sep="\t",
    index=False,
    na_rep="NaN",
)


# Create pair plot
sns.set_theme(
    style="white",
    context="notebook",
)

pair_grid = sns.pairplot(
    data=plot_df,
    vars=pair_features,
    hue=args.label_column,
    diag_kind="hist",
    plot_kws={
        "s": 28,
        "alpha": 0.70,
        "edgecolor": "none",
    },
    diag_kws={
        "bins": 20,
        "alpha": 0.50,
    },
    height=3.0,
)


# Add figure title and note
pair_grid.figure.suptitle(
    "Top Random Forest ARG Predictors",
    fontsize=16,
    fontweight="bold",
    y=1.02,
)

pair_grid.figure.text(
    0.5,
    0.01,
    "Axes show log10-transformed normalized ARG abundance. "
    "Zero-abundance values are omitted.",
    ha="center",
    fontsize=9,
)

pair_grid.figure.subplots_adjust(
    top=0.94,
    bottom=0.08,
)


# Save figure
pair_grid.figure.savefig(
    plot_path,
    dpi=300,
    bbox_inches="tight",
)

plt.close(pair_grid.figure)


print(f"Saved figure: {plot_path}")
print(f"Saved features: {feature_path}")
print(f"Saved pair-plot data: {data_path}")

print("\nSelected features:")
print(
    selected_features[
        ["pairplot_order", "feature", "rf_rank", "importance"]
    ].to_string(index=False)
)