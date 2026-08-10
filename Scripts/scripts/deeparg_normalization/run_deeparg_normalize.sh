#!/bin/bash
#SBATCH --job-name=deeparg_normalize
#SBATCH --output=/home/eccc_gialy/shared/scripts/deeparg_normalization/deeparg_normalize_%j.log
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=16G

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

# bedtools must be installed in this env first:
#   conda activate deeparg_env
#   conda install -c bioconda -c conda-forge bedtools

python /home/eccc_gialy/shared/scripts/deeparg_normalization/deeparg_16s_normalization.py "$origin_dir" "$START" "$END"