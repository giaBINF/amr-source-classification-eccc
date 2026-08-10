#!/bin/bash
#SBATCH --job-name=deeparg_test
#SBATCH --output=deeparg_test_%j.log
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=48:00:00

set -e

source ~/shared/anaconda3/etc/profile.d/conda.sh
conda activate deeparg_env

mkdir -p ~/shared/deeparg_test/output

rm -f ~/shared/deeparg_test/output/goose_SRR21527943*

deeparg predict \
  --model SS \
  --input-file ~/shared/deeparg_test/input/SRR21527943_1_trimmed.fasta \
  --output-file ~/shared/deeparg_test/output/goose_SRR21527943 \
  --data-path ~/shared/deeparg_db \
  --type nucl