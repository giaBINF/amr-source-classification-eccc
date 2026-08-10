#!/bin/bash
#SBATCH --job-name=args_goose
#SBATCH --output=args_goose_%j.log
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=24:00:00

# Load conda
source ~/shared/anaconda3/etc/profile.d/conda.sh
conda activate args_oap_clean

# Run ARGs-OAP stage one
args_oap stage_one \
  -i ~/shared/goose_trimmed \
  -o ~/shared/goose_args_stage1 \
  -f fastq.gz \
  -t 8 \
  --keep

# Run ARGs-OAP stage two
args_oap stage_two \
  -i ~/shared/goose_args_stage1 \
  -o ~/shared/goose_args_stage2