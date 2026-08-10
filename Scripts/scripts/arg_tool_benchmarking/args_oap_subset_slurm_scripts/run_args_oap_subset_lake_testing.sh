#!/bin/bash
#SBATCH --job-name=args_lak
#SBATCH --output=args_lake_testing_subset_%j.log
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=12:00:00

set -e

# Load conda
source ~/shared/anaconda3/etc/profile.d/conda.sh
conda activate args_oap_clean

# Make output folder
mkdir -p ~/shared/subset_args

# Run ARGs-OAP stage one
args_oap stage_one \
  -i ~/shared/subset_test/lake_testing \
  -o ~/shared/subset_args/lake_testing_stage1 \
  -f fastq.gz \
  -t 8 \
  --keep

# Run ARGs-OAP stage two
args_oap stage_two \
  -i ~/shared/subset_args/lake_testing_stage1 \
  -o ~/shared/subset_args/lake_testing_stage2
