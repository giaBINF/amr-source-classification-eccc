#!/usr/bin/env python3
"""Plot the top class-associated Random Forest ARG predictors."""

import argparse
import json
from pathlib import Path

import joblib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns


# ---------------------------------------------------------------------
# Command-line arguments
# ---------------------------------------------------------------------

parser = argparse.ArgumentParser(
    description=(
        "Plot class-associated ARG predictors selected from the "
        "strongest global Random Forest features."
    )
)

parser.add_argument(
    "--train",
    default="/home/eccc_gialy/shared/deeparg_train.tsv",
    help="Training dataset in TSV format.",
)

parser.add_argument(
    "--model",
    default=(
        "/home/eccc_gialy/shared/ml_results/stage2/"
        "RandomForest_best_estimator.joblib"
    ),
    help="Saved fitted Random Forest estimator.",
)

parser.add_argument(
    "--features",
    default=(
        "/home/eccc_gialy/shared/ml_results/stage2/"
        "feature_columns.json"
    ),
    help="JSON file containing the ordered feature names.",
)

parser.add_argument(
    "--label-column",
    default="class",
    help="Name of the class-label column in the training table.",
)

parser.add_argument(
    "--global-top-n",
    type=int,
    default=50,
    help="Number of top global Random Forest features considered.",
)

parser.add_argument(
    "--per-class",
    type=int,
    default=5,
    help="Number of predictors shown for each class.",
)

parser.add_argument(
    "--output-dir",
    default="/home/eccc_gialy/shared/ml_results/figures",
    help="Directory where the figure and tables will be saved.",
)

args = parser.parse_args()


# ---------------------------------------------------------------------
# Output paths
# ---------------------------------------------------------------------

output_dir = Path(args.output_dir)
output_dir.mkdir(parents=True, exist_ok=True)

figure_path = output_dir / "fig7_top_predictor_per_class.png"
selected_path = output_dir / "fig7_top_predictor_per_class.csv"
scores_path = output_dir / "fig7_all_class_feature_associations.csv"


# ---------------------------------------------------------------------
# Confirm that required input files exist
# ---------------------------------------------------------------------

required_inputs = [
    (Path(args.train), "training table"),
    (Path(args.model), "Random Forest model"),
    (Path(args.features), "feature-column file"),
]

for input_path, description in required_inputs:
    if not input_path.exists():
        raise FileNotFoundError(
            f"Could not find the {description}: {input_path}"
        )


# ---------------------------------------------------------------------
# Load data, feature names, and fitted model
# ---------------------------------------------------------------------

train_df = pd.read_csv(
    args.train,
    sep="\t",
)

with open(args.features, "r", encoding="utf-8") as handle:
    feature_names = json.load(handle)

if args.label_column not in train_df.columns:
    raise ValueError(
        f"Label column '{args.label_column}' was not found in "
        f"{args.train}."
    )

missing_features = [
    feature
    for feature in feature_names
    if feature not in train_df.columns
]

if missing_features:
    preview = ", ".join(missing_features[:10])

    raise ValueError(
        f"{len(missing_features)} model features were not found in the "
        f"training table. First missing features: {preview}"
    )

model = joblib.load(args.model)

if hasattr(model, "best_estimator_"):
    model = model.best_estimator_

if hasattr(model, "steps"):
    random_forest = model.steps[-1][1]
else:
    random_forest = model

if not hasattr(random_forest, "feature_importances_"):
    raise AttributeError(
        "The loaded estimator does not contain feature_importances_."
    )

if len(feature_names) != len(random_forest.feature_importances_):
    raise ValueError(
        "The number of feature names does not match the number of "
        "Random Forest feature-importance values."
    )


# ---------------------------------------------------------------------
# Rank features by global Random Forest importance
# ---------------------------------------------------------------------

importance_table = pd.DataFrame(
    {
        "feature": feature_names,
        "rf_importance": random_forest.feature_importances_,
    }
)

importance_table = (
    importance_table
    .sort_values(
        "rf_importance",
        ascending=False,
    )
    .reset_index(drop=True)
)

importance_table["global_rf_rank"] = (
    importance_table.index + 1
)

global_top_n = min(
    args.global_top_n,
    len(importance_table),
)

candidate_table = importance_table.head(
    global_top_n
).copy()

candidate_features = candidate_table[
    "feature"
].tolist()


# ---------------------------------------------------------------------
# Remove duplicated candidate names while preserving order
# ---------------------------------------------------------------------

seen_candidates = set()
deduplicated_candidates = []
duplicate_candidates = []

for feature in candidate_features:
    if feature in seen_candidates:
        duplicate_candidates.append(feature)
        continue

    seen_candidates.add(feature)
    deduplicated_candidates.append(feature)

if duplicate_candidates:
    print(
        f"WARNING: {len(duplicate_candidates)} duplicate feature name(s) "
        f"were found among the top {global_top_n} features."
    )

    print(
        "Duplicate names were retained only once for class-association "
        "scoring."
    )

candidate_features = deduplicated_candidates


# ---------------------------------------------------------------------
# Prepare ARG abundances
# ---------------------------------------------------------------------

X = train_df[feature_names].copy()

X = X.loc[:, ~X.columns.duplicated()]

X = X.apply(
    pd.to_numeric,
    errors="coerce",
).fillna(0.0)

y = train_df[
    args.label_column
].astype(str)


# ---------------------------------------------------------------------
# Log-transform ARG abundances
# ---------------------------------------------------------------------

X_log = pd.DataFrame(
    index=X.index,
    columns=X.columns,
    dtype=float,
)

for feature in X.columns:
    values = X[feature].clip(lower=0)
    positive_values = values[values > 0]

    if positive_values.empty:
        pseudocount = 1e-12
    else:
        pseudocount = positive_values.min() / 2

    X_log[feature] = np.log10(
        values + pseudocount
    )


# ---------------------------------------------------------------------
# Standardize each ARG across all training samples
# ---------------------------------------------------------------------

feature_means = X_log.mean(axis=0)

feature_sd = X_log.std(
    axis=0,
    ddof=0,
).replace(0, 1)

X_standardized = (
    X_log - feature_means
) / feature_sd


# ---------------------------------------------------------------------
# Calculate class-association scores
# ---------------------------------------------------------------------

score_rows = []

class_order = y.drop_duplicates().tolist()

for class_name in class_order:
    in_class = y == class_name
    outside_class = y != class_name

    class_mean = X_standardized.loc[
        in_class,
        candidate_features,
    ].mean()

    other_mean = X_standardized.loc[
        outside_class,
        candidate_features,
    ].mean()

    association_scores = (
        class_mean - other_mean
    )

    class_scores = pd.DataFrame(
        {
            "class": class_name,
            "feature": candidate_features,
            "association_score": association_scores.values,
        }
    )

    score_rows.append(class_scores)


association_table = pd.concat(
    score_rows,
    ignore_index=True,
)

association_table = association_table.merge(
    candidate_table[
        [
            "feature",
            "global_rf_rank",
            "rf_importance",
        ]
    ].drop_duplicates(
        subset="feature",
        keep="first",
    ),
    on="feature",
    how="left",
)

association_table.to_csv(
    scores_path,
    index=False,
)


# ---------------------------------------------------------------------
# Select the strongest predictors for each class
# ---------------------------------------------------------------------

selected = (
    association_table
    .sort_values(
        [
            "class",
            "association_score",
        ],
        ascending=[
            True,
            False,
        ],
    )
    .groupby(
        "class",
        sort=False,
        observed=True,
    )
    .head(args.per_class)
    .reset_index(drop=True)
)

selected["class_order"] = selected[
    "class"
].map(
    {
        class_name: index
        for index, class_name in enumerate(class_order)
    }
)

selected = (
    selected
    .sort_values(
        [
            "class_order",
            "association_score",
        ],
        ascending=[
            True,
            False,
        ],
    )
    .drop(columns="class_order")
)

# Save full predictor names in the output CSV
selected.to_csv(
    selected_path,
    index=False,
)


# ---------------------------------------------------------------------
# Shorter labels used only in the plotted figure
# ---------------------------------------------------------------------

label_map = {
    "PUROMYCIN_RESISTANCE_PROTEIN": "PUROMYCIN RESISTANCE",
    "STREPTOMYCIN_RESISTANCE_PROTEIN": "STREPTOMYCIN RESISTANCE",
    "LLMA_23S_RIBOSOMAL_RNA_METHYLTRANSFERASE": "LLMA 23S rRNA MTASE",
}

selected_plot = selected.copy()

selected_plot["feature_label"] = (
    selected_plot["feature"]
    .replace(label_map)
)


# ---------------------------------------------------------------------
# Create faceted bar plot
# ---------------------------------------------------------------------

sns.set_theme(
    style="ticks",
)

palette = dict(
    zip(
        class_order,
        sns.color_palette(
            "deep",
            len(class_order),
        ),
    )
)

grid = sns.FacetGrid(
    selected_plot,
    row="class",
    row_order=class_order,
    sharex=False,
    sharey=False,
    height=2.7,
    aspect=4.8,
    despine=False,
)


def draw_panel(data, **kwargs):
    """Draw one sorted horizontal bar plot."""

    class_name = data["class"].iloc[0]

    plot_data = data.sort_values(
        "association_score",
        ascending=True,
    )

    sns.barplot(
        data=plot_data,
        x="association_score",
        y="feature_label",
        order=plot_data["feature_label"].tolist(),
        color=palette[class_name],
        ax=plt.gca(),
    )


grid.map_dataframe(draw_panel)


# ---------------------------------------------------------------------
# Format each panel
# ---------------------------------------------------------------------

for ax, class_name in zip(
    grid.axes.flat,
    class_order,
):
    # Remove Seaborn's default "class = ..." title
    ax.set_title("")

    # Keep only the clean class heading
    ax.set_title(
        str(class_name),
        loc="left",
        fontsize=19,
        fontweight="bold",
        pad=7,
    )

    # Remove repeated x-axis titles
    ax.set_xlabel("")
    ax.set_ylabel("")

    ax.tick_params(
        axis="x",
        labelsize=13,
        width=1.2,
        length=5,
    )

    ax.tick_params(
        axis="y",
        labelsize=12,
        width=1.2,
        length=0,
        pad=3,
    )

    # Slant predictor names to reduce horizontal space
    for label in ax.get_yticklabels():
        label.set_rotation(18)
        label.set_horizontalalignment("right")
        label.set_verticalalignment("center")
        label.set_rotation_mode("anchor")
        label.set_fontweight("semibold")

    ax.spines["bottom"].set_linewidth(1.2)
    ax.spines["left"].set_visible(False)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)


# ---------------------------------------------------------------------
# Compact layout
# ---------------------------------------------------------------------

grid.figure.subplots_adjust(
    left=0.22,
    right=0.98,
    top=0.99,
    bottom=0.07,
    hspace=0.55,
)

# One shared x-axis label
grid.figure.text(
    0.60,
    0.018,
    "Class association score",
    ha="center",
    va="bottom",
    fontsize=15,
    fontweight="bold",
)


# ---------------------------------------------------------------------
# Save figure
# ---------------------------------------------------------------------

grid.savefig(
    figure_path,
    dpi=600,
    bbox_inches="tight",
)

plt.close(grid.figure)


# ---------------------------------------------------------------------
# Output summary
# ---------------------------------------------------------------------

print("\nSelected class-associated predictors:")

print(
    selected[
        [
            "class",
            "feature",
            "association_score",
            "global_rf_rank",
            "rf_importance",
        ]
    ].to_string(index=False)
)

print(f"\nSaved figure: {figure_path}")
print(f"Saved selected predictors: {selected_path}")
print(f"Saved all association scores: {scores_path}")