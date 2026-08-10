#!/usr/bin/env python3

import os
import csv
from collections import defaultdict, Counter

OLD_MASTER = os.path.expanduser("~/shared/normalized/master_with_abundance.tsv")
NEW_HUMAN  = os.path.expanduser("~/shared/ordination_out/resistome_long.tsv")
OUT_TABLE  = os.path.expanduser("~/shared/ordination_out/combined_human_environment_long.tsv")

KEEP_TOOLS = {"DeepARG", "ARGs-OAP"}


def strip_suffix(x):
    x = os.path.basename(str(x))
    for suf in [
        "_R1_trimmed", "_R2_trimmed",
        "_1_trimmed", "_2_trimmed",
        "_trimmed",
        "_R1", "_R2",
        "_1", "_2"
    ]:
        if x.endswith(suf):
            x = x[:-len(suf)]
    return x


def get_first_existing(row, names):
    for n in names:
        if n in row and row[n] != "":
            return row[n]
    return ""


def read_old_master(path):
    rows = []

    with open(path, newline="") as f:
        reader = csv.DictReader(f, delimiter="\t")
        print("Old master columns:", reader.fieldnames)

        for r in reader:
            tool = get_first_existing(r, ["tool", "Tool"])

            if tool not in KEEP_TOOLS:
                continue

            origin = get_first_existing(r, ["origin", "group", "source", "Origin"])

            # Drop old human rows so they are replaced by Manitoba/HongKong/HCT
            if origin.lower() == "human":
                continue

            sample = strip_suffix(get_first_existing(r, ["sample", "bio_sample", "Sample"]))
            feature = get_first_existing(r, ["ARO", "feature", "arg", "ARG", "subtype"])
            value = get_first_existing(r, ["abundance", "value", "rel", "count"])

            try:
                value = float(value)
            except:
                continue

            if origin and sample and feature and value > 0:
                rows.append((tool, origin, sample, feature, value))

    return rows


def read_new_human(path):
    rows = []

    rename_origin = {
        "Manitoba": "human_Manitoba",
        "HongKong": "human_HongKong",
        "HCT": "human_HCT"
    }

    with open(path, newline="") as f:
        reader = csv.DictReader(f, delimiter="\t")
        print("New human columns:", reader.fieldnames)

        for r in reader:
            tool = r["tool"]

            if tool not in KEEP_TOOLS:
                continue

            origin_raw = r["group"]
            origin = rename_origin.get(origin_raw, origin_raw)

            sample = strip_suffix(r["sample"])
            feature = r["feature"]

            try:
                value = float(r["value"])
            except:
                continue

            if sample and feature and value > 0:
                rows.append((tool, origin, sample, feature, value))

    return rows


def main():
    if not os.path.exists(OLD_MASTER):
        raise FileNotFoundError(f"Missing old master table: {OLD_MASTER}")

    if not os.path.exists(NEW_HUMAN):
        raise FileNotFoundError(f"Missing new human table: {NEW_HUMAN}")

    print("\nReading old environmental master...")
    old_rows = read_old_master(OLD_MASTER)
    print(f"Old rows kept: {len(old_rows)}")

    print("\nReading new human stool table...")
    new_rows = read_new_human(NEW_HUMAN)
    print(f"New human rows kept: {len(new_rows)}")

    agg = defaultdict(float)

    for tool, origin, sample, feature, value in old_rows + new_rows:
        agg[(tool, origin, sample, feature)] += value

    os.makedirs(os.path.dirname(OUT_TABLE), exist_ok=True)

    with open(OUT_TABLE, "w", newline="") as f:
        writer = csv.writer(f, delimiter="\t", lineterminator="\n")
        writer.writerow(["tool", "origin", "sample", "feature", "value"])

        for (tool, origin, sample, feature), value in sorted(agg.items()):
            writer.writerow([tool, origin, sample, feature, value])

    print(f"\nWrote: {OUT_TABLE}")
    print(f"Total rows: {len(agg)}")

    seen_samples = set()
    seen_features = defaultdict(set)

    for tool, origin, sample, feature in agg:
        seen_samples.add((tool, origin, sample))
        seen_features[tool].add(feature)

    counts = Counter((tool, origin) for tool, origin, sample in seen_samples)

    print("\nSamples per tool x origin:")
    for tool, origin in sorted(counts):
        print(f"{tool}\t{origin}\t{counts[(tool, origin)]}")

    print("\nFeatures per tool:")
    for tool in sorted(seen_features):
        print(f"{tool}\t{len(seen_features[tool])}")


if __name__ == "__main__":
    main()