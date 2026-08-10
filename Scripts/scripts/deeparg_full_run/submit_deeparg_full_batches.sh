#!/bin/bash

BATCH_SIZE=20

for dir in \
  goose_trimmed \
  bison_trimmed \
  cattle_trimmed \
  chicken_trimmed \
  flooding_trimmed \
  human_trimmed \
  lake_trimmed \
  sewage_eff_trimmed \
  sewage_inf_trimmed \
  swine_trimmed
do
    INPUT_DIR=~/shared/${dir}
    FILES=("$INPUT_DIR"/*_trimmed.fastq.gz)
    N=${#FILES[@]}

    echo "Submitting $dir: $N files"

    for START in $(seq 1 $BATCH_SIZE $N); do
        END=$((START + BATCH_SIZE - 1))

        if [ "$END" -gt "$N" ]; then
            END=$N
        fi

        echo "Submitting $dir batch $START-$END"

        sbatch ~/shared/scripts/deeparg_slurm_scripts/run_deeparg_full_batch.sh "$dir" "$START" "$END"
    done
done