#!/usr/bin/env python3
import csv, glob, os, sys
from collections import defaultdict

SAMPLES = {
    "HongKong": ["SRR21919625", "SRR21919626", "SRR21919663", "SRR21919664", "SRR21919671"],
    "HCT": ["SRR13221818", "SRR13221820", "SRR13221826", "SRR13697092", "SRR13697093"],
}

ORIG_DEEPARG_DIRS = {
    "HongKong": os.path.expanduser("~/shared/normalized/human_deeparg/HongKong"),
    "HCT": os.path.expanduser("~/shared/normalized/human_deeparg/HCT"),
}

ORIG_ARGSOAP_FILES = {
    "HongKong": os.path.expanduser("~/shared/normalized/human_argsoap/HongKong/HongKong_normalized.tsv"),
    "HCT": os.path.expanduser("~/shared/normalized/human_argsoap/HCT/HCT_normalized.tsv"),
}

DOWN_DEEPARG_DIR = os.path.expanduser("~/shared/normalized/downsample_deeparg")
DOWN_ARGSOAP_FILE = os.path.expanduser("~/shared/normalized/downsample_argsoap/downsample_normalized.tsv")

OUT = os.path.expanduser("~/shared/ordination_out/downsample_comparison_long.tsv")

def norm_aro(x):
    x = (x or "").strip()
    return x[4:] if x.upper().startswith("ARO:") else x

def clean_sample(name):
    s = os.path.basename(str(name)).replace("_normalized.tsv", "")
    s = s.replace("_trimmed", "")
    if s.endswith("_1") or s.endswith("_2"):
        s = s[:-2]
    return s

ALL_SAMPLES = {s: g for g, lst in SAMPLES.items() for s in lst}

def parse_deeparg_file(path):
    counts = defaultdict(float)
    header = None

    with open(path) as fh:
        for line in fh:
            if line.startswith("#") and not line.startswith("#ARG"):
                continue
            cols = line.rstrip("\n").split("\t")
            if header is None:
                header = cols
                aro_i = header.index("ARO")
                cnt_i = header.index("counts")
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

    return counts

def parse_argsoap_file(path, keep_samples):
    sums = defaultdict(float)

    non_comment_seen = 0
    line_a = None
    header = None
    samp_i = cnt_i = feat_i = None

    with open(path) as fh:
        for line in fh:
            if line.startswith("#") or not line.strip():
                continue

            cols = line.rstrip("\n").split("\t")
            non_comment_seen += 1

            # First non-comment line
            if non_comment_seen == 1:
                # Normal one-line header
                if "sample" in cols and "count" in cols:
                    header = cols
                    data_mode = True
                # Weird ARGs-OAP two-line header
                else:
                    line_a = cols
                    data_mode = False
                    continue

                samp_i = header.index("sample")
                cnt_i = header.index("count")

                if "ARO" in header:
                    feat_i = header.index("ARO")
                elif "subtype" in header:
                    feat_i = header.index("subtype")
                elif "gene" in header:
                    feat_i = header.index("gene")
                else:
                    sys.exit(f"ERROR: no ARO/subtype/gene column found in {path}\nheader={header}")

                continue

            # Second non-comment line for weird two-line header
            if header is None and line_a is not None:
                line_b = cols
                n_named = len(line_b)
                header = line_b + line_a[n_named:]

                try:
                    samp_i = header.index("sample")
                    cnt_i = header.index("count")
                except ValueError:
                    sys.exit(f"ERROR: sample/count not found in {path}\nheader={header}")

                if "ARO" in header:
                    feat_i = header.index("ARO")
                elif "subtype" in header:
                    feat_i = header.index("subtype")
                elif "gene" in header:
                    feat_i = header.index("gene")
                else:
                    sys.exit(f"ERROR: no ARO/subtype/gene column found in {path}\nheader={header}")

                continue

            # Data rows
            if len(cols) <= max(feat_i, samp_i, cnt_i):
                continue

            samp = clean_sample(cols[samp_i])

            if samp not in keep_samples:
                continue

            feature = norm_aro(cols[feat_i])

            try:
                c = float(cols[cnt_i])
            except ValueError:
                continue

            if feature and c > 0:
                sums[(samp, feature)] += c

    return sums

def deeparg_rows(version, source):
    rows = []

    if version == "original":
        for group, d in source.items():
            for sample in SAMPLES[group]:
                matches = glob.glob(os.path.join(d, f"{sample}*_normalized.tsv"))
                if not matches:
                    sys.exit(f"ERROR: no DeepARG normalized file for {sample} in {d}")

                counts = parse_deeparg_file(matches[0])
                for aro, c in counts.items():
                    rows.append(("DeepARG", group, sample, version, aro, c))

    else:
        for sample, group in ALL_SAMPLES.items():
            matches = glob.glob(os.path.join(source, f"*{sample}*_normalized.tsv"))
            if not matches:
                print(f"WARNING: no downsampled DeepARG file for {sample}")
                continue

            counts = parse_deeparg_file(matches[0])
            for aro, c in counts.items():
                rows.append(("DeepARG", group, sample, version, aro, c))

    return rows

def argsoap_rows(version, source):
    rows = []

    if version == "original":
        for group, path in source.items():
            print(f"Reading ARGs-OAP {group}: {path}")
            sums = parse_argsoap_file(path, set(SAMPLES[group]))
            for (samp, feature), v in sums.items():
                rows.append(("ARGs-OAP", group, samp, version, feature, v))
    else:
        print(f"Reading ARGs-OAP downsampled: {source}")
        sums = parse_argsoap_file(source, set(ALL_SAMPLES))
        for (samp, feature), v in sums.items():
            rows.append(("ARGs-OAP", ALL_SAMPLES[samp], samp, version, feature, v))

    return rows

if __name__ == "__main__":
    rows = []

    print("Reading ORIGINAL full-depth profiles...")
    rows += argsoap_rows("original", ORIG_ARGSOAP_FILES)
    rows += deeparg_rows("original", ORIG_DEEPARG_DIRS)

    print("Reading DOWNSAMPLED profiles...")
    rows += argsoap_rows("downsampled", DOWN_ARGSOAP_FILE)
    rows += deeparg_rows("downsampled", DOWN_DEEPARG_DIR)

    os.makedirs(os.path.dirname(OUT), exist_ok=True)

    with open(OUT, "w", newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(["tool", "group", "sample", "version", "feature", "value"])
        w.writerows(rows)

    print(f"\nwrote {len(rows)} rows -> {OUT}")