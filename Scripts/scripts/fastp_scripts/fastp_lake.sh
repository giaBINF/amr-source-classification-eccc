#!/bin/bash
#SBATCH --job-name=fastp_lake
#SBATCH --output=fastp_lake_%j.log
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=8G
#SBATCH --time=12:00:00

# Load conda
source ~/shared/anaconda3/etc/profile.d/conda.sh
conda activate base

# Set input and output directories
INPUT_DIR=~/shared/lake
OUTPUT_DIR=~/shared/lake_trimmed

mkdir -p $OUTPUT_DIR

# Loop through all single-end files
for R1 in $INPUT_DIR/*_R1.fastq.gz; do
    SAMPLE=$(basename $R1 | sed 's/_R1.fastq.gz//')

    fastp \
        -i $R1 \
        -o $OUTPUT_DIR/${SAMPLE}_R1_trimmed.fastq.gz \
        --max_len1 100 \
        --thread 4 \
        --html $OUTPUT_DIR/${SAMPLE}_report.html \
        --json $OUTPUT_DIR/${SAMPLE}_report.json
done