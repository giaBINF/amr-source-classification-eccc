#!/usr/bin/env python3

import csv
import glob
import os
from collections import defaultdict

ROOT = os.path.expanduser("~/shared/deeparg_full/output")
OUT = os.path.expanduser("~/shared/deeparg_ml_feature_matrix.tsv")

SUFFIX = ".mapping.ARG.merged.quant.subtype"

ORIGINS = {
    "cattle_trimmed": ("cattle", "Domestic"),
    "chicken_trimmed": ("chicken", "Domestic"),
    "swine_trimmed": ("swine", "Domestic"),
    "human_trimmed": ("human", "Human"),
    "bison_trimmed": ("bison", "Wild"),
    "goose_trimmed": ("goose", "Wild"),
    "sewage_inf_trimmed": ("sewage_inf", "WWTP"),
    "sewage_eff_trimmed": ("sewage_eff", "WWTP"),
    "lake_trimmed": ("lake", "Natural_environment"),
}

samples = []
all_args = set()

for folder, (origin, class_name) in ORIGINS.items():

    pattern = os.path.join(
        ROOT,
        folder,
        "normalized",
        "*" + SUFFIX
    )

    files = sorted(glob.glob(pattern))

    print("{}: {} files".format(folder, len(files)))

    for f in files:

        sample = os.path.basename(f).replace(SUFFIX, "")

        abundances = {}

        with open(f) as handle:

            reader = csv.DictReader(handle, delimiter="\t")

            for row in reader:

                arg = row["#ARG-group"]

                try:
                    abundance = float(row["16s-NormalizedReadCount"])
                except ValueError:
                    abundance = 0.0

                abundances[arg] = abundance
                all_args.add(arg)

        samples.append({
            "sample": sample,
            "origin": origin,
            "class": class_name,
            "abundances": abundances
        })

metadata = ["sample", "origin", "class"]
arg_columns = sorted(all_args)

with open(OUT, "w", newline="") as out:

    writer = csv.writer(out, delimiter="\t")

    writer.writerow(metadata + arg_columns)

    for sample in samples:

        row = [
            sample["sample"],
            sample["origin"],
            sample["class"]
        ]

        for arg in arg_columns:
            row.append(
                sample["abundances"].get(arg, 0)
            )

        writer.writerow(row)

print()
print("Finished!")
print("Samples:", len(samples))
print("ARG features:", len(arg_columns))
print("Output:", OUT)