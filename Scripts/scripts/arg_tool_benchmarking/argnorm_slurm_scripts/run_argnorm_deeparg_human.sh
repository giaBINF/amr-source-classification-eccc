#!/bin/bash
#SBATCH --job-name=argnorm_deeparg_human
#SBATCH --output=argnorm_deeparg_human_%j.log
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=1
#SBATCH --mem=4G
#SBATCH --time=12:00:00

set -e

source "$HOME/shared/anaconda3/etc/profile.d/conda.sh"
conda activate argnorm_env

ARGNORM="/shared/eccc_gialy/.pip/bin/argnorm"
"$ARGNORM" --help >/dev/null 2>&1 || { echo "ERROR: argnorm not found at $ARGNORM"; exit 1; }

OUTPUT_ROOT="$HOME/shared/normalized/human_deeparg"
mkdir -p "$OUTPUT_ROOT"

declare -A INPUTS=(
  [Manitoba]="$HOME/shared/deeparg_subset/output/human"
  [HongKong]="$HOME/shared/new_human_stool/raw_deeparg/output"
  [HCT]="$HOME/shared/new_human_stool/hct_nyc/raw_deeparg/output"
)

for ORIGIN in "${!INPUTS[@]}"; do
    INPUT_DIR="${INPUTS[$ORIGIN]}"
    OUT_DIR="$OUTPUT_ROOT/$ORIGIN"
    mkdir -p "$OUT_DIR"

    if [[ ! -d "$INPUT_DIR" ]]; then
        echo "WARNING: missing input directory for $ORIGIN: $INPUT_DIR"
        continue
    fi

    echo "[$(date +%T)] Checking $ORIGIN in $INPUT_DIR"

    for FILE in "$INPUT_DIR"/*.mapping.ARG; do
        [[ -e "$FILE" ]] || { echo "WARNING: no .mapping.ARG files found in $INPUT_DIR"; continue; }

        SAMPLE=$(basename "$FILE" .mapping.ARG)
        OUT="$OUT_DIR/${SAMPLE}_normalized.tsv"

        if [[ -s "$OUT" ]]; then
            echo "SKIP $ORIGIN : $SAMPLE already normalized"
            continue
        fi

        echo "[$(date +%T)] Normalizing $ORIGIN : $SAMPLE"
        "$ARGNORM" deeparg \
            -i "$FILE" \
            -o "$OUT"
    done
done

echo "Finished human DeepARG argNorm normalization"