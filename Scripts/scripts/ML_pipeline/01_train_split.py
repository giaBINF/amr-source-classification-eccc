import os
import pandas as pd
from sklearn.model_selection import train_test_split

# ============================================================
# 1. CONFIGURATION
# ============================================================
INPUT_FILE = os.path.expanduser("/home/eccc_gialy/shared/deeparg_ml_feature_matrix_merged.tsv")
TRAIN_FILE = os.path.expanduser("/home/eccc_gialy/shared/deeparg_train.tsv")
TEST_FILE = os.path.expanduser("/home/eccc_gialy/shared/deeparg_test.tsv")

TARGET_COL = "class"
RANDOM_SEED = 42
TEST_SIZE = 0.20

# ============================================================
# 2. LOAD DATA
# ============================================================
df = pd.read_csv(INPUT_FILE, sep="\t")

print("=" * 55)
print("INPUT DATA")
print("=" * 55)
print(f"Total samples   : {len(df)}")
print(f"Total columns   : {len(df.columns)}")
print(f"\nClass distribution (full dataset):")
print(df[TARGET_COL].value_counts().to_string())

# ============================================================
# 3. STRATIFIED TRAIN / TEST SPLIT
#    sklearn's train_test_split with stratify= preserves the
#    class proportions from the original dataset in both sets,
#    which is the recommended approach for imbalanced data
#    (lecture slides, Part 2, slide 91).
# ============================================================
train_df, test_df = train_test_split(
    df,
    test_size=TEST_SIZE,
    random_state=RANDOM_SEED,
    stratify=df[TARGET_COL],   # ensures proportional class representation
    shuffle=True,              # shuffle before splitting (good practice)
)

# ============================================================
# 4. REPORT SPLIT RESULTS
# ============================================================
print("\n" + "=" * 55)
print("SPLIT RESULTS")
print("=" * 55)
print(f"Training samples: {len(train_df)}  ({100*len(train_df)/len(df):.1f}%)")
print(f"Test samples    : {len(test_df)}   ({100*len(test_df)/len(df):.1f}%)")

print(f"\nClass counts in TRAINING set:")
print(train_df[TARGET_COL].value_counts().to_string())

print(f"\nClass counts in TEST set:")
print(test_df[TARGET_COL].value_counts().to_string())

# Verify class proportions are preserved (sanity check)
print(f"\nClass proportions (train vs test vs full) -- should be ~equal:")
full_props  = df[TARGET_COL].value_counts(normalize=True)
train_props = train_df[TARGET_COL].value_counts(normalize=True)
test_props  = test_df[TARGET_COL].value_counts(normalize=True)
check = pd.DataFrame({"full": full_props, "train": train_props, "test": test_props}).round(3)
print(check.to_string())

# ============================================================
# 5. SAVE OUTPUTS
#    Header and all columns preserved exactly as in the input.
#    Tab-separated, no extra index column.
# ============================================================
train_df.to_csv(TRAIN_FILE, sep="\t", index=False)
test_df.to_csv(TEST_FILE,  sep="\t", index=False)

print(f"\nSaved:")
print(f"  {TRAIN_FILE}  ({len(train_df)} samples)")
print(f"  {TEST_FILE}   ({len(test_df)} samples)")
print("\nReady for next stage: 5-fold stratified CV with SMOTE inside each fold.")