#!/bin/bash
# ===========================================================================
# Down-sample 5 HongKong + 5 HCT trimmed R1 files to Manitoba's read depth,
# at the READ level (seqtk), per Susanne's request. Re-running the ARG
# detectors on these down-sampled files (separately, after this) is what
# actually tests whether depth changes detection.
# ===========================================================================
set -e

# ---- Manitoba's per-sample depth (the down-sample TARGET) ----
# Manitoba's 5 samples range from 1,285,936 to 7,281,400 reads (~5.7x spread).
# Using the SHALLOWEST (SRR17289480) as the target -- the conservative match,
# so every down-sampled HK/HCT file ends up at or below ALL Manitoba samples.
TARGET_DEPTH=1285936

SEED=42
OUTDIR=~/shared/downsample_test
mkdir -p "$OUTDIR"

# 5 HongKong + 5 HCT trimmed R1 files (same first-5 convention used in the
# earlier tables/figures, for consistency across this project's analyses).
HK_FILES=(
  ~/shared/new_human_stool/raw_trimmed/SRR21919625_1_trimmed.fastq.gz
  ~/shared/new_human_stool/raw_trimmed/SRR21919626_1_trimmed.fastq.gz
  ~/shared/new_human_stool/raw_trimmed/SRR21919663_1_trimmed.fastq.gz
  ~/shared/new_human_stool/raw_trimmed/SRR21919664_1_trimmed.fastq.gz
  ~/shared/new_human_stool/raw_trimmed/SRR21919671_1_trimmed.fastq.gz
)
HCT_FILES=(
  ~/shared/new_human_stool/hct_nyc/raw_trimmed/SRR13221818_1_trimmed.fastq.gz
  ~/shared/new_human_stool/hct_nyc/raw_trimmed/SRR13221820_1_trimmed.fastq.gz
  ~/shared/new_human_stool/hct_nyc/raw_trimmed/SRR13221826_1_trimmed.fastq.gz
  ~/shared/new_human_stool/hct_nyc/raw_trimmed/SRR13697092_1_trimmed.fastq.gz
  ~/shared/new_human_stool/hct_nyc/raw_trimmed/SRR13697093_1_trimmed.fastq.gz
)

downsample_one() {
  local f="$1" group="$2"
  local sample=$(basename "$f" | sed 's/_1_trimmed.fastq.gz//')
  local n_reads=$(( $(zcat "$f" | wc -l) / 4 ))
  local out="$OUTDIR/${group}_${sample}_downsampled.fastq.gz"

  if (( n_reads <= TARGET_DEPTH )); then
    echo "SKIP $sample ($group): already <= target depth ($n_reads <= $TARGET_DEPTH)"
    cp "$f" "$out"
    return
  fi

  echo "Down-sampling $sample ($group): $n_reads -> $TARGET_DEPTH reads"
  seqtk sample -s"$SEED" "$f" "$TARGET_DEPTH" | gzip > "$out"
}

for f in "${HK_FILES[@]}";  do downsample_one "$f" HongKong; done
for f in "${HCT_FILES[@]}"; do downsample_one "$f" HCT; done

echo "Done. Down-sampled files in $OUTDIR"
echo "Next: re-run ARGs-OAP + DeepARG on these, same as the originals."