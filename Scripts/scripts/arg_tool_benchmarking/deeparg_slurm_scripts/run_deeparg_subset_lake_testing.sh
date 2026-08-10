#!/bin/bash
#SBATCH --job-name=deeparg_lak
#SBATCH --output=deeparg_lake_testing_subset_%j.log
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=48:00:00

set -e

# Load conda
source ~/shared/anaconda3/etc/profile.d/conda.sh
conda activate deeparg_env

# Set directories
INPUT_DIR=~/shared/subset_test/lake_testing
FASTA_DIR=~/shared/deeparg_subset/fasta/lake_testing
OUT_DIR=~/shared/deeparg_subset/output/lake_testing
DB_DIR=~/shared/deeparg_db

mkdir -p "$FASTA_DIR" "$OUT_DIR"

# Convert each trimmed FASTQ.GZ file to FASTA, then run DeepARG predict
for fq in "$INPUT_DIR"/*_trimmed.fastq.gz; do
    sample=$(basename "$fq" _trimmed.fastq.gz)
    fasta="$FASTA_DIR/${sample}_trimmed.fasta"
    out="$OUT_DIR/${sample}"

    echo "Processing $sample"

    # Convert FASTQ to FASTA
    zcat "$fq" | awk 'NR%4==1 {print ">" substr($0,2)} NR%4==2 {print}' > "$fasta"

    # Run DeepARG
    deeparg predict \
      --model SS \
      --input-file "$fasta" \
      --output-file "$out" \
      --data-path "$DB_DIR" \
      --type nucl

    echo "Finished $sample"
done

echo "Finished DeepARG subset for lake_testing"
