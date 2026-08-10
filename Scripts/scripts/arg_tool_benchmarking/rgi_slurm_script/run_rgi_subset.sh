#!/bin/bash
#SBATCH --job-name=rgi_subset
#SBATCH --output=rgi_subset_%j.log
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=12:00:00

set -e

source ~/shared/anaconda3/etc/profile.d/conda.sh
conda activate rgi_env

# Make sure an origin was provided
ORIGIN=$1

if [ -z "$ORIGIN" ]; then
    echo "Usage: sbatch run_rgi_subset.sh <origin>"
    exit 1
fi

# Important: allows RGI --local to find localDB
cd ~/shared/card_db

mkdir -p ~/shared/rgi_subset/"$ORIGIN"

if [ "$ORIGIN" = "bison" ]; then

    for R1 in ~/shared/subset_test/bison/*_R1_trimmed.fastq.gz; do
        SAMPLE=$(basename "$R1" | sed 's/_R1_trimmed.fastq.gz//')
        R2=~/shared/subset_test/bison/${SAMPLE}_R2_trimmed.fastq.gz
        echo "Processing paired-end sample: $SAMPLE"
        rgi bwt \
            -1 "$R1" \
            -2 "$R2" \
            -a kma \
            -n 8 \
            -o ~/shared/rgi_subset/bison/"${SAMPLE}" \
            --local \
            --clean

    done

else

    for READ in ~/shared/subset_test/"$ORIGIN"/*_trimmed.fastq.gz; do

        SAMPLE=$(basename "$READ" \
            | sed 's/_1_trimmed.fastq.gz//' \
            | sed 's/_R1_trimmed.fastq.gz//' \
            | sed 's/_R1_001_trimmed.fastq.gz//' \
            | sed 's/_R1_renamed_trimmed.fastq.gz//')

        echo "Processing single-end sample: $SAMPLE"

        rgi bwt \
            -1 "$READ" \
            -a kma \
            -n 8 \
            -o ~/shared/rgi_subset/"$ORIGIN"/"${SAMPLE}" \
            --local \
            --clean

    done

fi

echo "Finished RGI subset for $ORIGIN"