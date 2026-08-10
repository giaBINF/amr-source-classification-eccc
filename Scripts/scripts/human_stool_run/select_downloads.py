#!/usr/bin/env python3
"""Pick N runs from a cohort, emit a download URL list and an md5 checklist.
Locates columns by HEADER NAME, so it works no matter the ENA field order."""
import argparse, csv, random, sys

ap = argparse.ArgumentParser()
ap.add_argument("--ena", required=True)
ap.add_argument("--cohort", required=True)
ap.add_argument("--n", type=int, default=65)
ap.add_argument("--seed", type=int, default=42)
ap.add_argument("--rawdir", default="raw")
ap.add_argument("--out-prefix", default="meta/dl")
a = ap.parse_args()

with open(a.ena, newline="") as f:
    rows = list(csv.DictReader(f, delimiter="\t"))
for need in ("run_accession", "fastq_ftp", "fastq_md5"):
    if need not in rows[0]:
        sys.exit(f"ERROR: column '{need}' not in {a.ena}. Re-pull ENA including fastq_ftp,fastq_md5.")

info = {r["run_accession"]: r for r in rows}
cohort = [l.strip() for l in open(a.cohort) if l.strip()]
missing = [c for c in cohort if c not in info]
if missing:
    sys.exit(f"ERROR: {len(missing)} cohort accessions not in ENA file, e.g. {missing[:3]}")

random.seed(a.seed)
pick = sorted(random.sample(cohort, min(a.n, len(cohort))))
if len(cohort) < a.n:
    print(f"WARNING: cohort has only {len(cohort)} < N={a.n}; taking all of them.", file=sys.stderr)

urls, md5s = [], []
for run in pick:
    ftp = info[run]["fastq_ftp"].split(";")
    md5 = info[run]["fastq_md5"].split(";")
    for u, m in zip(ftp, md5):
        if not u:
            continue
        urls.append("https://" + u)
        md5s.append(f"{m}  {a.rawdir}/{u.split('/')[-1]}")

open(f"{a.out_prefix}.selected.txt", "w").write("\n".join(pick) + "\n")
open(f"{a.out_prefix}.urls.txt", "w").write("\n".join(urls) + "\n")
open(f"{a.out_prefix}.md5.txt", "w").write("\n".join(md5s) + "\n")
print(f"selected {len(pick)} runs -> {len(urls)} files")