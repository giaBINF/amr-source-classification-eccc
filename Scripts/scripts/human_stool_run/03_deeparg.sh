#!/bin/bash
#SBATCH --job-name=deeparg_hum
#SBATCH --output=deeparg_%j.log
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G

set -e

source ~/shared/anaconda3/etc/profile.d/conda.sh
conda activate deeparg_env

unset PYTHONPATH
export PYTHONNOUSERSITE=1

IN=~/shared/$1_trimmed
FASTA_DIR=~/shared/$1_deeparg/fasta
OUT_DIR=~/shared/$1_deeparg/output
DB_DIR=~/shared/deeparg_db

mkdir -p "$FASTA_DIR" "$OUT_DIR"

for fq in "$IN"/*_trimmed.fastq.gz; do
    sample=$(basename "$fq" _trimmed.fastq.gz)
    fasta="$FASTA_DIR/${sample}_trimmed.fasta"
    out="$OUT_DIR/${sample}"

    echo "Processing $sample"

    zcat "$fq" | awk 'NR%4==1 {print ">" substr($0,2)} NR%4==2 {print}' > "$fasta"

    deeparg predict \
      --model SS \
      --input-file "$fasta" \
      --output-file "$out" \
      --data-path "$DB_DIR" \
      --type nucl

    echo "Finished $sample"
done

echo "Finished DeepARG for $1"