import re
import sys
from difflib import SequenceMatcher
from pathlib import Path

import pandas as pd


# ============================================================
# CONFIGURATION
# ============================================================

INPUT_FILE = Path("/home/eccc_gialy/shared/deeparg_ml_feature_matrix_merged.tsv")
OUTPUT_FILE = Path("/home/eccc_gialy/shared/similar_arg_name_candidates.tsv")

META_COLS = ["sample", "origin", "class"]

# Minimum similarity for names that are not exact punctuation variants.
# Raise this value for fewer, stricter matches.
SIMILARITY_THRESHOLD = 0.88


def uppercase_name(name: str) -> str:
    """Convert a feature name to uppercase without removing characters."""
    return str(name).upper().strip()


def remove_spacing(name: str) -> str:
    """Remove whitespace only."""
    return re.sub(r"\s+", "", uppercase_name(name))


def remove_basic_formatting(name: str) -> str:
    """
    Remove common formatting characters while preserving apostrophes.

    Apostrophes are preserved because distinctions such as 3' versus 3''
    may be biologically meaningful.
    """
    return re.sub(r"[()\[\]{}_\-\s./]", "", uppercase_name(name))


def alphanumeric_only(name: str) -> str:
    """
    Remove all non-alphanumeric characters.

    This is used only as a broad warning signal. It can create false
    matches, such as APH(3')-I versus APH(3'')-I.
    """
    return re.sub(r"[^A-Z0-9]", "", uppercase_name(name))


def similarity_score(name1: str, name2: str) -> float:
    """Calculate character similarity after standardizing case and spacing."""
    n1 = remove_spacing(name1)
    n2 = remove_spacing(name2)
    return SequenceMatcher(None, n1, n2).ratio()


def classify_pair(name1: str, name2: str) -> tuple[str, float]:
    """
    Determine why a pair was flagged.

    Returns:
        reason, similarity score
    """

    upper1 = uppercase_name(name1)
    upper2 = uppercase_name(name2)

    spacing1 = remove_spacing(name1)
    spacing2 = remove_spacing(name2)

    formatted1 = remove_basic_formatting(name1)
    formatted2 = remove_basic_formatting(name2)

    broad1 = alphanumeric_only(name1)
    broad2 = alphanumeric_only(name2)

    score = similarity_score(name1, name2)

    if upper1 == upper2 and name1 != name2:
        return "capitalization difference", score

    if spacing1 == spacing2 and upper1 != upper2:
        return "spacing difference", score

    if formatted1 == formatted2 and upper1 != upper2:
        return "punctuation or formatting difference", score

    if broad1 == broad2 and formatted1 != formatted2:
        return (
            "broad punctuation match; review carefully because meaningful "
            "symbols may have been removed",
            score,
        )

    if score >= SIMILARITY_THRESHOLD:
        return "high spelling similarity", score

    return "", score


def main() -> None:
    if not INPUT_FILE.exists():
        print(f"ERROR: Input file not found:\n{INPUT_FILE}")
        sys.exit(1)

    try:
        df = pd.read_csv(INPUT_FILE, sep="\t", nrows=1)
    except Exception as exc:
        print(f"ERROR: Could not read input file:\n{exc}")
        sys.exit(1)

    missing_meta = [col for col in META_COLS if col not in df.columns]

    if missing_meta:
        print(
            "ERROR: The following metadata columns were not found:\n"
            f"{missing_meta}\n\n"
            "Update META_COLS so it matches the matrix."
        )
        sys.exit(1)

    feature_cols = [col for col in df.columns if col not in META_COLS]

    print(f"Total feature columns: {len(feature_cols)}")
    print("Comparing feature names...")

    candidates = []

    for i, name1 in enumerate(feature_cols):
        for name2 in feature_cols[i + 1:]:
            reason, score = classify_pair(name1, name2)

            if reason:
                candidates.append(
                    {
                        "gene_1": name1,
                        "gene_2": name2,
                        "reason_flagged": reason,
                        "similarity_score": round(score, 3),
                        "gene_1_basic_format": remove_basic_formatting(name1),
                        "gene_2_basic_format": remove_basic_formatting(name2),
                        "gene_1_alphanumeric": alphanumeric_only(name1),
                        "gene_2_alphanumeric": alphanumeric_only(name2),
                        "CARD_review": "",
                        "decision": "",
                        "notes": "",
                    }
                )

    if not candidates:
        print("No suspiciously similar feature names were found.")
        return

    result = pd.DataFrame(candidates)

    reason_order = {
        "capitalization difference": 1,
        "spacing difference": 2,
        "punctuation or formatting difference": 3,
        (
            "broad punctuation match; review carefully because meaningful "
            "symbols may have been removed"
        ): 4,
        "high spelling similarity": 5,
    }

    result["reason_order"] = result["reason_flagged"].map(reason_order)

    result = result.sort_values(
        by=["reason_order", "similarity_score", "gene_1", "gene_2"],
        ascending=[True, False, True, True],
    ).drop(columns=["reason_order"])

    result.to_csv(OUTPUT_FILE, sep="\t", index=False)

    print(f"Candidate pairs found: {len(result)}")
    print(f"Review table written to:\n{OUTPUT_FILE.resolve()}")

    print("\nCounts by reason:")
    print(result["reason_flagged"].value_counts().to_string())

    print(
        "\nNothing was merged. Use the CARD_review, decision, and notes "
        "columns to record your manual review."
    )


if __name__ == "__main__":
    main()