import pandas as pd

# Load feature matrix
df = pd.read_csv("/home/eccc_gialy/shared/deeparg_ml_feature_matrix.tsv", sep="\t")

# Check that both columns exist
if "TET40" in df.columns and "TET(40)" in df.columns:
    # Add abundances together
    df["TET40"] = df["TET40"] + df["TET(40)"]

    # Remove the duplicate column
    df = df.drop(columns=["TET(40)"])

    # Save updated matrix
    df.to_csv("deeparg_ml_feature_matrix_merged.tsv", sep="\t", index=False)

    print("Successfully merged TET(40) into TET40.")
    print(f"Columns after merge: {len(df.columns)}")

else:
    print("One or both TET columns were not found.")