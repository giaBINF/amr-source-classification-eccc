#!/bin/bash
#SBATCH --job-name=deeparg_full
#SBATCH --output=/home/eccc_gialy/shared/scripts/deeparg_slurm_scripts/deeparg_full_%j.log
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G

set -e

origin_dir=$1
START=$2
END=$3

source ~/shared/anaconda3/etc/profile.d/conda.sh
conda activate deeparg_env

unset PYTHONPATH
unset PYTHONHOME
export PYTHONNOUSERSITE=1
export PYTHONPATH=/home/eccc_gialy/shared/anaconda3/envs/deeparg_env/lib/python2.7/site-packages

INPUT_DIR=~/shared/${origin_dir}
FASTA_DIR=~/shared/deeparg_full/fasta/${origin_dir}
OUT_DIR=~/shared/deeparg_full/output/${origin_dir}
DB_DIR=~/shared/deeparg_db

mkdir -p "$FASTA_DIR" "$OUT_DIR"

FILES=("$INPUT_DIR"/*_trimmed.fastq.gz)

echo "Input folder: $INPUT_DIR"
echo "Batch: $START to $END"
echo "Total files found: ${#FILES[@]}"

for fq in "${FILES[@]:$((START-1)):$((END-START+1))}"; do
    sample=$(basename "$fq" _trimmed.fastq.gz)
    fasta="$FASTA_DIR/${sample}_trimmed.fasta"
    out="$OUT_DIR/${sample}"

    if [ -s "${out}.mapping.ARG" ]; then
        echo "Skipping $sample because output already exists"
        continue
    fi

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

echo "Finished DeepARG batch for $origin_dir: $START to $END"