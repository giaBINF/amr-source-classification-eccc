#!/bin/bash
#SBATCH --job-name=args_lake_testing
#SBATCH --output=args_lake_testing_%j.log
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=48:00:00

# Stop if any command fails
set -e

# Load conda
source ~/shared/anaconda3/etc/profile.d/conda.sh
conda activate args_oap_clean

# Set input and output directories
INPUT_DIR=~/shared/lake_testing_trimmed
STAGE1_OUT=~/shared/lake_testing_args_stage1
STAGE2_OUT=~/shared/lake_testing_args_stage2

mkdir -p "$STAGE1_OUT" "$STAGE2_OUT"

# Run ARGs-OAP stage one
args_oap stage_one \
  -i "$INPUT_DIR" \
  -o "$STAGE1_OUT" \
  -f fastq.gz \
  -t 8 \
  --keep

# Run ARGs-OAP stage two
args_oap stage_two \
  -i "$STAGE1_OUT" \
  -o "$STAGE2_OUT"
