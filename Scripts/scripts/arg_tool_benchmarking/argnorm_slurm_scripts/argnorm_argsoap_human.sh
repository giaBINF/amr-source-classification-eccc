#!/bin/bash
#SBATCH --job-name=argnorm_argsoap_human
#SBATCH --output=argnorm_argsoap_human_%j.log
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=1
#SBATCH --mem=4G
#SBATCH --time=12:00:00

set -e

source ~/shared/anaconda3/etc/profile.d/conda.sh
conda activate argnorm_env

# Use the full path to argnorm so it works on the compute node even if
# `conda activate` doesn't put it on PATH there. (pip installed it here.)
ARGNORM="/shared/eccc_gialy/.pip/bin/argnorm"
"$ARGNORM" --help >/dev/null 2>&1 || { echo "ERROR: argnorm not found at $ARGNORM"; exit 1; }

OUTPUT_ROOT="$HOME/shared/normalized/human_argsoap"
mkdir -p "$OUTPUT_ROOT"

declare -A STAGE2=(
  [Manitoba]="$HOME/shared/subset_args/human_stage2"
  [HongKong]="$HOME/shared/new_human_stool/raw_argsoap/stage2"
  [HCT]="$HOME/shared/new_human_stool/hct_nyc/raw_argsoap/stage2"
)

for ORIGIN in "${!STAGE2[@]}"; do
    FILE="${STAGE2[$ORIGIN]}/blastout.filtered.txt"
    OUT="$OUTPUT_ROOT/$ORIGIN/${ORIGIN}_normalized.tsv"
    if [[ ! -f "$FILE" ]]; then echo "WARNING: missing $FILE"; continue; fi
    # skip if already done (Manitoba finished earlier)
    if [[ -s "$OUT" ]]; then echo "SKIP $ORIGIN (already normalized)"; continue; fi
    mkdir -p "$OUTPUT_ROOT/$ORIGIN"
    echo "[$(date +%T)] Normalizing $ORIGIN ..."
    "$ARGNORM" argsoap -i "$FILE" -o "$OUT"
    echo "[$(date +%T)] done $ORIGIN"
done

echo "Finished ARGs-OAP normalization (human)"