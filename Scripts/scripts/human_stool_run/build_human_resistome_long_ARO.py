#!/usr/bin/env python3

import csv
import glob
import os
import sys
from collections import defaultdict

DEEPARG_DIRS = {
    "Manitoba": os.path.expanduser("~/shared/normalized/human_deeparg/Manitoba"),
    "HongKong": os.path.expanduser("~/shared/normalized/human_deeparg/HongKong"),
    "HCT": os.path.expanduser("~/shared/normalized/human_deeparg/HCT"),
}

ARGSOAP_FILES = {
    "Manitoba": os.path.expanduser("~/shared/normalized/human_argsoap/Manitoba/Manitoba_normalized.tsv"),
    "HongKong": os.path.expanduser("~/shared/normalized/human_argsoap/HongKong/HongKong_normalized.tsv"),
    "HCT": os.path.expanduser("~/shared/normalized/human_argsoap/HCT/HCT_normalized.tsv"),
}

OUT = os.path.expanduser("~/shared/ordination_out/resistome_long.tsv")

# Use all available samples. Change to 5 for quick testing.
N_PER_GROUP = 5


def norm_aro(x):
    x = (x or "").strip()
    return x[4:] if x.upper().startswith("ARO:") else x


def clean_sample(name):
    s = os.path.basename(str(name)).replace("_normalized.tsv", "")
    s = s.replace("_trimmed", "")

    for suf in ["_R1", "_R2", "_1", "_2"]:
        if s.endswith(suf):
            s = s[:-len(suf)]

    return s


def pick(items, n):
    items = sorted(items)
    if n is None or len(items) <= n:
        return items
    return items[:n]


def deeparg_rows():
    rows = []

    for group, d in DEEPARG_DIRS.items():
        files = pick(glob.glob(os.path.join(d, "*_normalized.tsv")), N_PER_GROUP)

        if not files:
            sys.exit(f"ERROR: no DeepARG normalized files found in {d}")

        for f in files:
            sample = clean_sample(f)
            counts = defaultdict(float)
            header = None

            with open(f) as fh:
                for line in fh:
                    if line.startswith("#") and not line.startswith("#ARG"):
                        continue

                    cols = line.rstrip("\n").split("\t")

                    if header is None:
                        header = cols
                        try:
                            aro_i = header.index("ARO")
                            cnt_i = header.index("counts")
                        except ValueError:
                            sys.exit(
                                f"ERROR: ARO/counts column not found in {f}\n"
                                f"Header was: {header}"
                            )
                        continue

                    if len(cols) <= max(aro_i, cnt_i):
                        continue

                    aro = norm_aro(cols[aro_i])

                    try:
                        c = float(cols[cnt_i])
                    except ValueError:
                        c = 1.0

                    if aro and c > 0:
                        counts[aro] += c

            for aro, c in counts.items():
                rows.append(("DeepARG", group, sample, aro, c))

        print(f"[DeepARG] {group}: {len(files)} samples")

    return rows


def argsoap_rows():
    rows = []

    for group, path in ARGSOAP_FILES.items():
        if not os.path.exists(path):
            sys.exit(f"ERROR: missing ARGs-OAP normalized file: {path}")

        sums = defaultdict(float)
        samples_seen = set()

        with open(path) as fh:
            line_a = None
            line_b = None
            header = None

            for line in fh:
                if line.startswith("#"):
                    continue

                cols = line.rstrip("\n").split("\t")

                if line_a is None:
                    line_a = cols
                    continue

                if line_b is None:
                    line_b = cols

                    # Real structure from your files:
                    # line_a columns 1-18 = numeric labels, 19-25 = ARO fields
                    # line_b columns 1-18 = real ARGs-OAP fields, 19-25 = blanks
                    # So the true header is line_b first 18 + line_a from 19 onward.
                    header = line_b[:18] + line_a[18:]

                    try:
                        aro_i = header.index("ARO")
                        sample_i = header.index("sample")
                        count_i = header.index("count")
                    except ValueError:
                        sys.exit(
                            f"ERROR: expected ARGs-OAP columns not found in {path}\n"
                            f"Header was: {header}"
                        )

                    continue

                if len(cols) <= max(aro_i, sample_i, count_i):
                    continue

                aro = norm_aro(cols[aro_i])
                sample = clean_sample(cols[sample_i])

                try:
                    c = float(cols[count_i])
                except ValueError:
                    continue

                if aro and sample and c > 0:
                    sums[(sample, aro)] += c
                    samples_seen.add(sample)

        keep_samples = set(pick(sorted(samples_seen), N_PER_GROUP))

        for (sample, aro), c in sums.items():
            if sample in keep_samples:
                rows.append(("ARGs-OAP", group, sample, aro, c))

        print(f"[ARGs-OAP] {group}: {len(keep_samples)} samples")

    return rows


def main():
    print("Reading human ARGs-OAP normalized files...")
    rows = argsoap_rows()

    print("Reading human DeepARG normalized files...")
    rows += deeparg_rows()

    os.makedirs(os.path.dirname(OUT), exist_ok=True)

    with open(OUT, "w", newline="") as f:
        writer = csv.writer(f, delimiter="\t", lineterminator="\n")
        writer.writerow(["tool", "group", "sample", "feature", "value"])
        writer.writerows(rows)

    print(f"\nWrote {len(rows)} rows -> {OUT}")
    print("Feature column uses bare ARO accessions.")


if __name__ == "__main__":
    main()