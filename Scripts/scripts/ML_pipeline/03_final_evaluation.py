#!/usr/bin/env python3


import os
import joblib
import numpy as np
import pandas as pd

from sklearn.metrics import (
    balanced_accuracy_score,
    f1_score,
    matthews_corrcoef,
    confusion_matrix,
    classification_report,
)

from sklearn.preprocessing import LabelEncoder

from sklearn.ensemble import RandomForestClassifier

from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from imblearn.pipeline import Pipeline as ImbPipeline
from imblearn.over_sampling import SMOTE


# --------------------------------------------------
# Configuration
# --------------------------------------------------

TRAIN_FILE = os.path.expanduser("~/shared/deeparg_train.tsv")
TEST_FILE  = os.path.expanduser("~/shared/deeparg_test.tsv")

OUT_DIR = os.path.expanduser("~/shared/ml_results/stage3")

os.makedirs(OUT_DIR, exist_ok=True)

META = ["sample","origin","class"]

RANDOM_SEED = 42


# --------------------------------------------------
# Load data
# --------------------------------------------------

train = pd.read_csv(TRAIN_FILE, sep="\t")
test  = pd.read_csv(TEST_FILE, sep="\t")

feature_cols = [c for c in train.columns if c not in META]

X_train = train[feature_cols].values
X_test  = test[feature_cols].values

y_train = train["class"].values
y_test  = test["class"].values


# --------------------------------------------------
# Encode labels
# --------------------------------------------------

le = LabelEncoder()

y_train_enc = le.fit_transform(y_train)
y_test_enc  = le.transform(y_test)


# --------------------------------------------------
# Best model from Stage 2
# --------------------------------------------------

model = ImbPipeline([

    ("scaler",
        StandardScaler()),

    ("smote",
        SMOTE(random_state=RANDOM_SEED)),

    ("rf",
        RandomForestClassifier(

            random_state=RANDOM_SEED,

            n_estimators=100,

            max_depth=None,

            n_jobs=-1

        ))
])


print("Training final Random Forest...")

model.fit(X_train, y_train_enc)


# --------------------------------------------------
# Predict TEST SET
# --------------------------------------------------

y_pred = model.predict(X_test)


# --------------------------------------------------
# Metrics
# --------------------------------------------------

bal_acc = balanced_accuracy_score(y_test_enc, y_pred)

macro_f1 = f1_score(
    y_test_enc,
    y_pred,
    average="macro"
)

mcc = matthews_corrcoef(
    y_test_enc,
    y_pred
)

print()

print("Final test performance")

print("----------------------")

print(f"Balanced Accuracy : {bal_acc:.4f}")

print(f"Macro F1          : {macro_f1:.4f}")

print(f"MCC               : {mcc:.4f}")

print()


# --------------------------------------------------
# Confusion matrix
# --------------------------------------------------

cm = confusion_matrix(
    y_test_enc,
    y_pred
)

cm_df = pd.DataFrame(
    cm,
    index=le.classes_,
    columns=le.classes_
)

cm_df.to_csv(
    os.path.join(
        OUT_DIR,
        "confusion_matrix_test.csv"
    )
)


# --------------------------------------------------
# Classification report
# --------------------------------------------------

report = classification_report(
    y_test_enc,
    y_pred,
    target_names=le.classes_
)

with open(
    os.path.join(
        OUT_DIR,
        "classification_report.txt"
    ),
    "w"
) as f:

    f.write(report)


# --------------------------------------------------
# Save predictions
# --------------------------------------------------

predictions = test[META].copy()

predictions["predicted_class"] = le.inverse_transform(y_pred)

predictions.to_csv(

    os.path.join(
        OUT_DIR,
        "test_predictions.tsv"
    ),

    sep="\t",

    index=False

)


# --------------------------------------------------
# Save metrics
# --------------------------------------------------

metrics = pd.DataFrame({

    "BalancedAccuracy":[bal_acc],

    "MacroF1":[macro_f1],

    "MCC":[mcc]

})

metrics.to_csv(

    os.path.join(
        OUT_DIR,
        "test_metrics.csv"
    ),

    index=False

)


# --------------------------------------------------
# Save trained model
# --------------------------------------------------

joblib.dump(

    model,

    os.path.join(
        OUT_DIR,
        "best_model.joblib"
    )

)

print("Saved results to")

print(OUT_DIR)