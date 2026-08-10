#!/bin/bash
#SBATCH --job-name=args_hum
#SBATCH --output=args_%j.log
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G

set -e

source ~/shared/anaconda3/etc/profile.d/conda.sh
conda activate args_oap_clean

unset PYTHONPATH
export PYTHONNOUSERSITE=1

IN=~/shared/$1_trimmed
OUT=~/shared/$1_argsoap

mkdir -p "$OUT"

args_oap stage_one \
  -i "$IN" \
  -o "$OUT/stage1" \
  -f fastq.gz \
  -t 8 \
  --keep

args_oap stage_two \
  -i "$OUT/stage1" \
  -o "$OUT/stage2"