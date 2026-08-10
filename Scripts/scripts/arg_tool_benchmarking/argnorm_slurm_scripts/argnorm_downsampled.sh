#!/bin/bash
#SBATCH --job-name=argnorm_downsample
#SBATCH --output=argnorm_downsample_%j.log
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=1
#SBATCH --mem=4G
#SBATCH --time=12:00:00

set -e
source ~/shared/anaconda3/etc/profile.d/conda.sh
conda activate argnorm_env

ARGNORM="/shared/eccc_gialy/.pip/bin/argnorm"
"$ARGNORM" --help >/dev/null 2>&1 || { echo "ERROR: argnorm not found at $ARGNORM"; exit 1; }

# ---- ARGs-OAP: argNorm the downsample_test stage2 blastout.filtered.txt ----
AO_OUT="$HOME/shared/normalized/downsample_argsoap"
mkdir -p "$AO_OUT"
AO_FILE="$HOME/shared/downsample_test_argsoap/stage2/blastout.filtered.txt"
if [[ -f "$AO_FILE" ]]; then
    echo "[$(date +%T)] Normalizing ARGs-OAP downsample_test ..."
    "$ARGNORM" argsoap -i "$AO_FILE" -o "$AO_OUT/downsample_normalized.tsv"
    echo "[$(date +%T)] done ARGs-OAP"
else
    echo "WARNING: missing $AO_FILE"
fi

# ---- DeepARG: argNorm each sample's *.mapping.ARG individually ----
DA_OUT="$HOME/shared/normalized/downsample_deeparg"
mkdir -p "$DA_OUT"
for f in "$HOME"/shared/downsample_test_deeparg/output/*.mapping.ARG; do
    [[ -f "$f" ]] || continue
    s=$(basename "$f" .mapping.ARG)
    OUT="$DA_OUT/${s}_normalized.tsv"
    if [[ -s "$OUT" ]]; then echo "SKIP $s (already normalized)"; continue; fi
    echo "[$(date +%T)] Normalizing DeepARG $s ..."
    "$ARGNORM" deeparg -i "$f" -o "$OUT"
done

echo "Finished argNorm for down-sampled outputs."