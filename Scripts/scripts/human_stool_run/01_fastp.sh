#!/bin/bash
#SBATCH --job-name=fastp_r1
#SBATCH --output=fastp_%j.log
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=8G

source ~/shared/anaconda3/etc/profile.d/conda.sh
conda activate base

INPUT_DIR=~/shared/$1
OUTPUT_DIR=~/shared/$1_trimmed
mkdir -p $OUTPUT_DIR

for R1 in $INPUT_DIR/*_1.fastq.gz; do
    SAMPLE=$(basename $R1 | sed 's/_1.fastq.gz//')
    fastp \
        -i $R1 \
        -o $OUTPUT_DIR/${SAMPLE}_1_trimmed.fastq.gz \
        --max_len1 100 \
        --thread 4 \
        --html $OUTPUT_DIR/${SAMPLE}_report.html \
        --json $OUTPUT_DIR/${SAMPLE}_report.json
done