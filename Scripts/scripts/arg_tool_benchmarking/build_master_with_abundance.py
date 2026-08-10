#!/usr/bin/env python3

import csv
import glob
import os
from collections import defaultdict
 
# ----------------------------- CONFIG -------------------------------------
RGI_ROOT     = os.path.expanduser("~/shared/rgi_subset")           # */*.gene_mapping_data.txt
DEEPARG_ROOT = os.path.expanduser("~/shared/normalized/deeparg")   # */*_normalized.tsv (argNorm)
ARGSOAP_FILE = os.path.expanduser("~/shared/normalized/argsoap_merged.tsv")
OUT_FILE     = os.path.expanduser("~/shared/normalized/master_with_abundance.tsv")
# --------------------------------------------------------------------------
 
 
def norm_aro(x):
    """ 'ARO:3000001' -> '3000001' """
    x = (x or "").strip()
    return x[4:] if x.startswith("ARO:") else (x[3:] if x.startswith("ARO") and x[3:4].isdigit() else x)
 
 
def read_tsv(path):
    with open(path, newline="") as fh:
        yield from csv.DictReader(fh, delimiter="\t")
 
 
rows = []  # each: (origin, sample, tool, ARO, abundance)
 
# ---- RGI: sum "All Mapped Reads" per ARO, per sample ----
rgi_files = glob.glob(os.path.join(RGI_ROOT, "*", "*.gene_mapping_data.txt"))
print(f"RGI files: {len(rgi_files)}")
for f in rgi_files:
    origin = os.path.basename(os.path.dirname(f))
    sample = os.path.basename(f).replace(".gene_mapping_data.txt", "")
    sums = defaultdict(float)
    for r in read_tsv(f):
        aro = norm_aro(r.get("ARO Accession", ""))
        try:
            ab = float(r.get("All Mapped Reads", "") or 0)
        except ValueError:
            continue
        if aro:
            sums[aro] += ab
    for aro, ab in sums.items():
        rows.append((origin, sample, "RGI", aro, ab))
 
# ---- DeepARG: count reads (rows) per ARO, per sample ----
da_files = glob.glob(os.path.join(DEEPARG_ROOT, "*", "*_normalized.tsv"))
print(f"DeepARG files: {len(da_files)}")
for f in da_files:
    origin = os.path.basename(os.path.dirname(f))
    sample = os.path.basename(f).replace("_normalized.tsv", "")
    counts = defaultdict(int)
    with open(f, newline="") as fh:
        lines = (ln for ln in fh if not ln.startswith("# argNorm"))
        for r in csv.DictReader(lines, delimiter="\t"):
            aro = norm_aro(r.get("ARO", ""))
            if aro:
                counts[aro] += 1
    for aro, c in counts.items():
        rows.append((origin, sample, "DeepARG", aro, c))
 
# ---- ARGs-OAP: sum abundance per ARO, per sample (single merged file) ----
print("Reading ARGs-OAP merged table...")
ao_sums = defaultdict(float)
ao_keys = {}
for r in read_tsv(ARGSOAP_FILE):
    aro = norm_aro(r.get("ARO", ""))
    try:
        ab = float(r.get("abundance", "") or 0)
    except ValueError:
        continue
    if aro and ab > 0:
        key = (r.get("origin", ""), r.get("sample", ""), aro)
        ao_sums[key] += ab
        ao_keys[key] = key
for (origin, sample, aro), ab in ao_sums.items():
    rows.append((origin, sample, "ARGs-OAP", aro, ab))
 
# ---- write ----
rows = [r for r in rows if r[4] > 0]
with open(OUT_FILE, "w", newline="") as out:
    w = csv.writer(out, delimiter="\t")
    w.writerow(["origin", "sample", "tool", "ARO", "abundance"])
    w.writerows(rows)
 
print(f"\nDONE -> {OUT_FILE}")
print(f"Total rows: {len(rows)}")
per_tool = defaultdict(int)
for r in rows:
    per_tool[r[2]] += 1
print("Rows per tool:")
for tool, n in sorted(per_tool.items()):
    print(f"  {tool:10} {n}")
 