#!/bin/bash
#SBATCH --job-name=fastp_bison
#SBATCH --output=fastp_bison_%j.log
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=8G
#SBATCH --time=12:00:00
# Load conda

source ~/shared/anaconda3/etc/profile.d/conda.sh
conda activate base

# Set input and output directories

INPUT_DIR=~/shared/bison
OUTPUT_DIR=~/shared/bison_trimmed
mkdir -p $OUTPUT_DIR

# Loop through all single-end files

for R1 in $INPUT_DIR/*_R1.fastq.gz; do
    R2="${R1/_R1.fastq.gz/_R2.fastq.gz}"
    SAMPLE=$(basename $R1 | sed 's/_R1.fastq.gz//')
    fastp \
    -i $R1 -I $R2 \
    -o $OUTPUT_DIR/${SAMPLE}_R1_trimmed.fastq.gz \
    -O $OUTPUT_DIR/${SAMPLE}_R2_trimmed.fastq.gz \
    --detect_adapter_for_pe \
    --max_len1 100 \
    --max_len2 100 \
    --thread 4 \
    --html $OUTPUT_DIR/${SAMPLE}_report.html \
    --json $OUTPUT_DIR/${SAMPLE}_report.json
done