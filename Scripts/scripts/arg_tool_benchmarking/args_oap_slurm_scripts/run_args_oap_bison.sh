#!/bin/bash
#SBATCH --job-name=args_bison
#SBATCH --output=args_bison_%j.log
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G


set -e

# Load conda
source ~/shared/anaconda3/etc/profile.d/conda.sh
conda activate args_oap_clean

# Set input and output directories
INPUT_DIR=~/shared/bison_R1_only_no102
STAGE1_OUT=~/shared/bison_args_stage1_no102
STAGE2_OUT=~/shared/bison_args_stage2_no102

mkdir -p "$STAGE1_OUT" "$STAGE2_OUT"

# Run ARGs-OAP stage one
args_oap stage_one \
  -i "$INPUT_DIR" \
  -o "$STAGE1_OUT" \
  -f fastq.gz \
  -t 8

# Run ARGs-OAP stage two
args_oap stage_two \
  -i "$STAGE1_OUT" \
  -o "$STAGE2_OUT"
  