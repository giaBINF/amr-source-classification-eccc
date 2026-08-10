#!/bin/bash

set -e
DATASET="$1"
if [ -z "$DATASET" ]; then echo "usage: $0 <dataset_folder_under_~/shared>"; exit 1; fi

jid_fastp=$(sbatch --parsable 01_fastp.sh        "$DATASET")
echo "submitted fastp     : $jid_fastp"

jid_args=$(sbatch  --parsable --dependency=afterok:$jid_fastp 02_argsoap.sh "$DATASET")
echo "submitted ARGs-OAP  : $jid_args  (waits for fastp)"

jid_deep=$(sbatch  --parsable --dependency=afterok:$jid_fastp 03_deeparg.sh "$DATASET")
echo "submitted DeepARG   : $jid_deep  (waits for fastp)"