import argparse

import joblib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from sklearn.base import clone
from sklearn.model_selection import learning_curve, StratifiedKFold
from sklearn.preprocessing import LabelEncoder


# --------------------------------------------------
# Arguments
# --------------------------------------------------

parser = argparse.ArgumentParser()

parser.add_argument(
    "-i",
    "--train_file",
    required=True,
    help="Path to deeparg_train.tsv"
)

parser.add_argument(
    "-m",
    "--model",
    required=True,
    help="Path to RandomForest_best_estimator.joblib"
)

parser.add_argument(
    "-o",
    "--outfile",
    default="learning_curve.png",
    help="Output image path"
)

parser.add_argument(
    "--name",
    default="Random Forest",
    help="Model name displayed in the figure title"
)

args = parser.parse_args()


# --------------------------------------------------
# Load training data
# --------------------------------------------------

META_COLUMNS = [
    "sample",
    "origin",
    "class"
]

train_df = pd.read_csv(
    args.train_file,
    sep="\t"
)

feature_columns = [
    column
    for column in train_df.columns
    if column not in META_COLUMNS
]

X = (
    train_df[feature_columns]
    .apply(pd.to_numeric, errors="raise")
    .to_numpy(dtype=float)
)

label_encoder = LabelEncoder()

y = label_encoder.fit_transform(
    train_df["class"].astype(str).to_numpy()
)

print("Training samples:", len(train_df))
print("ARG features:", len(feature_columns))
print("Classes:", list(label_encoder.classes_))


# --------------------------------------------------
# Load and clone the saved model
# --------------------------------------------------

saved_model = joblib.load(
    args.model
)

plot_model = clone(
    saved_model
)

plot_model.set_params(
    smote__k_neighbors=1
)


# --------------------------------------------------
# Cross-validation setup
# --------------------------------------------------

cv = StratifiedKFold(
    n_splits=5,
    shuffle=True,
    random_state=42
)


# --------------------------------------------------
# Calculate learning curve
# --------------------------------------------------

training_fractions = np.linspace(
    0.30,
    1.00,
    8
)

sizes, training_scores, validation_scores = learning_curve(
    estimator=plot_model,
    X=X,
    y=y,
    train_sizes=training_fractions,
    cv=cv,
    scoring="balanced_accuracy",
    n_jobs=1,
    error_score="raise",
    shuffle=True,
    random_state=42
)


# --------------------------------------------------
# Summarize scores
# --------------------------------------------------

training_mean = training_scores.mean(
    axis=1
)

training_std = training_scores.std(
    axis=1
)

validation_mean = validation_scores.mean(
    axis=1
)

validation_std = validation_scores.std(
    axis=1
)

print("\nTraining sizes:")
print(sizes)

print("\nMean training balanced accuracy:")
print(training_mean)

print("\nMean cross-validation balanced accuracy:")
print(validation_mean)


# --------------------------------------------------
# Plot
# --------------------------------------------------

fig, ax = plt.subplots(
    figsize=(8, 6)
)

ax.plot(
    sizes,
    training_mean,
    marker="o",
    linestyle="-",
    label="Training score"
)

ax.fill_between(
    sizes,
    training_mean - training_std,
    training_mean + training_std,
    alpha=0.15
)

ax.plot(
    sizes,
    validation_mean,
    marker="o",
    linestyle="-",
    label="Cross-validation score"
)

ax.fill_between(
    sizes,
    validation_mean - validation_std,
    validation_mean + validation_std,
    alpha=0.15
)

ax.set_xlabel(
    "Training set size",
    fontsize=11
)

ax.set_ylabel(
    "Balanced accuracy",
    fontsize=11
)

ax.set_ylim(
    0,
    1.05
)

ax.set_title(
    "Learning Curve - {}".format(args.name),
    fontsize=12,
    fontweight="bold"
)

ax.legend(
    loc="lower right"
)

ax.grid(
    alpha=0.3
)

plt.tight_layout()

plt.savefig(
    args.outfile,
    dpi=300,
    bbox_inches="tight"
)

print("\nSaved:", args.outfile)