#!/usr/bin/env python3
import json
import os
from collections import Counter

import joblib
import numpy as np
import pandas as pd

from sklearn.base import clone
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    balanced_accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    matthews_corrcoef,
)
from sklearn.model_selection import GridSearchCV, StratifiedKFold
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.svm import SVC

from imblearn.over_sampling import SMOTE
from imblearn.pipeline import Pipeline as ImbPipeline


# ============================================================
# 1. CONFIGURATION
# ============================================================

TRAIN_FILE = os.path.expanduser(
    "~/shared/deeparg_train.tsv"
)

RESULTS_DIR = os.path.expanduser(
    "~/shared/ml_results/stage2"
)

META_COLS = [
    "sample",
    "origin",
    "class",
]

TARGET_COL = "class"

RANDOM_SEED = 42
N_FOLDS = 5

# Use the CPUs assigned by SLURM when available.
# Otherwise, use one CPU during an interactive run.
N_JOBS = int(
    os.environ.get("SLURM_CPUS_PER_TASK", "1")
)

os.makedirs(RESULTS_DIR, exist_ok=True)


# ============================================================
# 2. LOAD AND CHECK TRAINING DATA
# ============================================================

print("=" * 65)
print("STAGE 2: MODEL SELECTION")
print("=" * 65)

if not os.path.exists(TRAIN_FILE):
    raise FileNotFoundError(
        "Training file does not exist: {}".format(TRAIN_FILE)
    )

train_df = pd.read_csv(
    TRAIN_FILE,
    sep="\t"
)

missing_meta = [
    column
    for column in META_COLS
    if column not in train_df.columns
]

if missing_meta:
    raise ValueError(
        "Missing metadata columns: {}".format(missing_meta)
    )

feature_cols = [
    column
    for column in train_df.columns
    if column not in META_COLS
]

if not feature_cols:
    raise ValueError(
        "No ARG feature columns were found."
    )

# Convert all predictors to numeric.
X_df = train_df[feature_cols].apply(
    pd.to_numeric,
    errors="coerce"
)

missing_values = int(X_df.isna().sum().sum())

if missing_values > 0:
    raise ValueError(
        "Feature matrix contains {} missing or non-numeric values.".format(
            missing_values
        )
    )

X = X_df.to_numpy(
    dtype=float
)

y_text = train_df[TARGET_COL].astype(str).to_numpy()

label_encoder = LabelEncoder()
y = label_encoder.fit_transform(y_text)

class_names = list(label_encoder.classes_)

print("Training samples : {}".format(len(train_df)))
print("ARG features     : {}".format(len(feature_cols)))
print("Classes          : {}".format(len(class_names)))
print("CV folds         : {}".format(N_FOLDS))
print("Parallel jobs    : {}".format(N_JOBS))

print("\nClass distribution:")

for class_name in class_names:
    count = int(
        np.sum(y_text == class_name)
    )
    print("  {:22s} {}".format(class_name, count))


# Save information required by Stage 3.
joblib.dump(
    label_encoder,
    os.path.join(
        RESULTS_DIR,
        "label_encoder.joblib"
    )
)

with open(
    os.path.join(
        RESULTS_DIR,
        "feature_columns.json"
    ),
    "w"
) as handle:
    json.dump(
        feature_cols,
        handle,
        indent=2
    )


# ============================================================
# 3. DEFINE STRATIFIED CROSS-VALIDATION
# ============================================================

cv = StratifiedKFold(
    n_splits=N_FOLDS,
    shuffle=True,
    random_state=RANDOM_SEED
)


# ============================================================
# 4. DEFINE MODELS AND HYPERPARAMETER GRIDS
#
# StandardScaler is placed before SMOTE because SMOTE uses
# nearest-neighbour distances.
#
# Random Forest itself does not require scaling, but the scaler
# is retained before SMOTE so synthetic samples are generated
# from a scaled feature space.
# ============================================================

models = {
    "LogisticRegression": {
        "pipeline": ImbPipeline([
            (
                "scaler",
                StandardScaler()
            ),
            (
                "smote",
                SMOTE(
                    random_state=RANDOM_SEED,
                    k_neighbors=5
                )
            ),
            (
                "clf",
                LogisticRegression(
                    solver="lbfgs",
                    max_iter=5000,
                    random_state=RANDOM_SEED
                )
            ),
        ]),
        "grid": {
            "clf__C": [
                0.01,
                0.1,
                1.0,
                10.0,
            ],
        },
    },

    "SVM": {
        "pipeline": ImbPipeline([
            (
                "scaler",
                StandardScaler()
            ),
            (
                "smote",
                SMOTE(
                    random_state=RANDOM_SEED,
                    k_neighbors=5
                )
            ),
            (
                "clf",
                SVC(
                    kernel="rbf",
                    random_state=RANDOM_SEED
                )
            ),
        ]),
        "grid": {
            "clf__C": [
                0.1,
                1.0,
                10.0,
            ],
            "clf__gamma": [
                "scale",
                "auto",
            ],
        },
    },

    "RandomForest": {
        "pipeline": ImbPipeline([
            (
                "scaler",
                StandardScaler()
            ),
            (
                "smote",
                SMOTE(
                    random_state=RANDOM_SEED,
                    k_neighbors=5
                )
            ),
            (
                "clf",
                RandomForestClassifier(
                    random_state=RANDOM_SEED,

                    # GridSearchCV handles parallel model fits.
                    # Keeping RF at one thread avoids nested
                    # parallelization on the HPC.
                    n_jobs=1
                )
            ),
        ]),
        "grid": {
            "clf__n_estimators": [
                100,
                300,
                500,
            ],
            "clf__max_depth": [
                None,
                10,
                20,
            ],
        },
    },
}


# ============================================================
# 5. GRID SEARCH AND OUT-OF-FOLD EVALUATION
# ============================================================

summary_rows = []
best_estimators = {}

for model_name, config in models.items():

    print("\n" + "=" * 65)
    print("MODEL: {}".format(model_name))
    print("=" * 65)

    grid_search = GridSearchCV(
        estimator=config["pipeline"],
        param_grid=config["grid"],
        scoring="balanced_accuracy",
        cv=cv,
        refit=True,
        n_jobs=N_JOBS,
        verbose=1,
        return_train_score=True,
        error_score="raise"
    )

    grid_search.fit(
        X,
        y
    )

    best_estimator = grid_search.best_estimator_
    best_estimators[model_name] = best_estimator

    print("\nBest parameters:")
    print(grid_search.best_params_)

    print(
        "Best GridSearchCV balanced accuracy: {:.4f}".format(
            grid_search.best_score_
        )
    )

    # Save the full GridSearchCV results.
    grid_results = pd.DataFrame(
        grid_search.cv_results_
    )

    grid_results.to_csv(
        os.path.join(
            RESULTS_DIR,
            "{}_grid_search_results.csv".format(model_name)
        ),
        index=False
    )

    # Save the best estimator.
    # GridSearchCV has already refitted it on all 356 training samples.
    joblib.dump(
        best_estimator,
        os.path.join(
            RESULTS_DIR,
            "{}_best_estimator.joblib".format(model_name)
        )
    )

    # --------------------------------------------------------
    # Generate one out-of-fold prediction for every sample.
    #
    # The best hyperparameters are treated as fixed here.
    # Within every fold, the full pipeline is fitted only on
    # the training portion of that fold.
    # --------------------------------------------------------

    out_of_fold_predictions = np.full(
        shape=len(y),
        fill_value=-1,
        dtype=int
    )

    fold_rows = []

    for fold_number, (train_index, validation_index) in enumerate(
        cv.split(X, y),
        start=1
    ):

        X_fold_train = X[train_index]
        X_fold_validation = X[validation_index]

        y_fold_train = y[train_index]
        y_fold_validation = y[validation_index]

        fold_pipeline = clone(
            best_estimator
        )

        fold_pipeline.fit(
            X_fold_train,
            y_fold_train
        )

        fold_predictions = fold_pipeline.predict(
            X_fold_validation
        )

        out_of_fold_predictions[
            validation_index
        ] = fold_predictions

        fold_balanced_accuracy = balanced_accuracy_score(
            y_fold_validation,
            fold_predictions
        )

        fold_macro_f1 = f1_score(
            y_fold_validation,
            fold_predictions,
            average="macro",
            zero_division=0
        )

        fold_mcc = matthews_corrcoef(
            y_fold_validation,
            fold_predictions
        )

        fold_rows.append({
            "fold": fold_number,
            "training_samples": len(train_index),
            "validation_samples": len(validation_index),
            "balanced_accuracy": fold_balanced_accuracy,
            "macro_f1": fold_macro_f1,
            "mcc": fold_mcc,
        })

        print(
            "Fold {}: balanced accuracy={:.4f}, "
            "macro F1={:.4f}, MCC={:.4f}".format(
                fold_number,
                fold_balanced_accuracy,
                fold_macro_f1,
                fold_mcc
            )
        )

    if np.any(out_of_fold_predictions < 0):
        raise RuntimeError(
            "Some samples did not receive an out-of-fold prediction."
        )

    fold_df = pd.DataFrame(
        fold_rows
    )

    fold_df.to_csv(
        os.path.join(
            RESULTS_DIR,
            "{}_fold_scores.csv".format(model_name)
        ),
        index=False
    )

    mean_balanced_accuracy = float(
        fold_df["balanced_accuracy"].mean()
    )

    std_balanced_accuracy = float(
        fold_df["balanced_accuracy"].std(ddof=1)
    )

    mean_macro_f1 = float(
        fold_df["macro_f1"].mean()
    )

    std_macro_f1 = float(
        fold_df["macro_f1"].std(ddof=1)
    )

    mean_mcc = float(
        fold_df["mcc"].mean()
    )

    std_mcc = float(
        fold_df["mcc"].std(ddof=1)
    )

    # --------------------------------------------------------
    # Out-of-fold metrics across all training samples
    # --------------------------------------------------------

    oof_balanced_accuracy = balanced_accuracy_score(
        y,
        out_of_fold_predictions
    )

    oof_macro_f1 = f1_score(
        y,
        out_of_fold_predictions,
        average="macro",
        zero_division=0
    )

    oof_mcc = matthews_corrcoef(
        y,
        out_of_fold_predictions
    )

    # --------------------------------------------------------
    # Out-of-fold confusion matrix
    # --------------------------------------------------------

    cm = confusion_matrix(
        y,
        out_of_fold_predictions,
        labels=np.arange(len(class_names))
    )

    cm_df = pd.DataFrame(
        cm,
        index=class_names,
        columns=class_names
    )

    cm_df.index.name = "true_class"
    cm_df.columns.name = "predicted_class"

    cm_df.to_csv(
        os.path.join(
            RESULTS_DIR,
            "{}_oof_confusion_matrix.csv".format(model_name)
        )
    )

    # --------------------------------------------------------
    # Out-of-fold classification report
    # --------------------------------------------------------

    report = classification_report(
        y,
        out_of_fold_predictions,
        labels=np.arange(len(class_names)),
        target_names=class_names,
        zero_division=0,
        output_dict=True
    )

    report_df = pd.DataFrame(
        report
    ).transpose()

    report_df.to_csv(
        os.path.join(
            RESULTS_DIR,
            "{}_oof_classification_report.csv".format(model_name)
        )
    )

    # Save sample-level out-of-fold predictions.
    prediction_df = train_df[
        [
            "sample",
            "origin",
            "class",
        ]
    ].copy()

    prediction_df["predicted_class"] = (
        label_encoder.inverse_transform(
            out_of_fold_predictions
        )
    )

    prediction_df["correct"] = (
        prediction_df["class"]
        == prediction_df["predicted_class"]
    )

    prediction_df.to_csv(
        os.path.join(
            RESULTS_DIR,
            "{}_oof_predictions.tsv".format(model_name)
        ),
        sep="\t",
        index=False
    )

    print("\nCross-validation summary:")

    print(
        "  Balanced accuracy: {:.4f} +/- {:.4f}".format(
            mean_balanced_accuracy,
            std_balanced_accuracy
        )
    )

    print(
        "  Macro F1         : {:.4f} +/- {:.4f}".format(
            mean_macro_f1,
            std_macro_f1
        )
    )

    print(
        "  MCC              : {:.4f} +/- {:.4f}".format(
            mean_mcc,
            std_mcc
        )
    )

    print("\nOut-of-fold results over all training samples:")

    print(
        "  Balanced accuracy: {:.4f}".format(
            oof_balanced_accuracy
        )
    )

    print(
        "  Macro F1         : {:.4f}".format(
            oof_macro_f1
        )
    )

    print(
        "  MCC              : {:.4f}".format(
            oof_mcc
        )
    )

    print("\nOut-of-fold confusion matrix:")
    print(cm_df.to_string())

    summary_rows.append({
        "model": model_name,
        "best_parameters": json.dumps(
            grid_search.best_params_,
            sort_keys=True
        ),
        "grid_search_balanced_accuracy": grid_search.best_score_,
        "cv_balanced_accuracy_mean": mean_balanced_accuracy,
        "cv_balanced_accuracy_std": std_balanced_accuracy,
        "cv_macro_f1_mean": mean_macro_f1,
        "cv_macro_f1_std": std_macro_f1,
        "cv_mcc_mean": mean_mcc,
        "cv_mcc_std": std_mcc,
        "oof_balanced_accuracy": oof_balanced_accuracy,
        "oof_macro_f1": oof_macro_f1,
        "oof_mcc": oof_mcc,
    })


# ============================================================
# 6. SAVE MODEL COMPARISON
# ============================================================

summary_df = pd.DataFrame(
    summary_rows
)

summary_df = summary_df.sort_values(
    by="cv_balanced_accuracy_mean",
    ascending=False
).reset_index(drop=True)

summary_file = os.path.join(
    RESULTS_DIR,
    "cv_model_summary.csv"
)

summary_df.to_csv(
    summary_file,
    index=False
)

print("\n" + "=" * 65)
print("MODEL COMPARISON")
print("=" * 65)

display_columns = [
    "model",
    "cv_balanced_accuracy_mean",
    "cv_macro_f1_mean",
    "cv_mcc_mean",
]

print(
    summary_df[display_columns].to_string(
        index=False
    )
)


# ============================================================
# 7. RECORD SELECTED MODEL
# ============================================================

best_model_name = summary_df.iloc[0]["model"]

best_model_information = {
    "selected_model": best_model_name,
    "selection_metric": "mean 5-fold balanced accuracy",
    "random_seed": RANDOM_SEED,
    "number_of_folds": N_FOLDS,
    "training_samples": int(len(train_df)),
    "number_of_features": int(len(feature_cols)),
    "classes": class_names,
}

with open(
    os.path.join(
        RESULTS_DIR,
        "selected_model.json"
    ),
    "w"
) as handle:
    json.dump(
        best_model_information,
        handle,
        indent=2
    )

print("\n" + "=" * 65)
print("SELECTED MODEL")
print("=" * 65)

print(
    "Best model by mean CV balanced accuracy: {}".format(
        best_model_name
    )
)

print(
    "Balanced accuracy: {:.4f}".format(
        summary_df.iloc[0][
            "cv_balanced_accuracy_mean"
        ]
    )
)

print(
    "Macro F1: {:.4f}".format(
        summary_df.iloc[0][
            "cv_macro_f1_mean"
        ]
    )
)

print(
    "MCC: {:.4f}".format(
        summary_df.iloc[0][
            "cv_mcc_mean"
        ]
    )
)

print("\nSaved Stage 2 results to:")
print("  {}".format(RESULTS_DIR))

print("\nImportant:")
print(
    "  These are internal model-selection results from the training set."
)
print(
    "  Final performance must be evaluated using deeparg_test.tsv."
)