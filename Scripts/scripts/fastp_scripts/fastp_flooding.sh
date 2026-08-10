#!/bin/bash
#SBATCH --job-name=fastp_flooding
#SBATCH --output=fastp_flooding_%j.log
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=8G
#SBATCH --time=02:00:00

# Load conda
source ~/shared/anaconda3/etc/profile.d/conda.sh
conda activate base

# Set input and output directories
INPUT_DIR=~/shared/flooding
OUTPUT_DIR=~/shared/flooding_trimmed

mkdir -p $OUTPUT_DIR

# Loop through all single-end files
for R1 in $INPUT_DIR/*_L001_R1_001.fastq.gz; do
    SAMPLE=$(basename $R1 | sed 's/_L001_R1_001.fastq.gz//')

    fastp \
        -i $R1 \
        -o $OUTPUT_DIR/${SAMPLE}_1_trimmed.fastq.gz \
        --max_len1 100 \
        --thread 4 \
        --html $OUTPUT_DIR/${SAMPLE}_report.html \
        --json $OUTPUT_DIR/${SAMPLE}_report.json
done