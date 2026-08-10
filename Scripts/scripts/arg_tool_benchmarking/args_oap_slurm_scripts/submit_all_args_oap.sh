#!/bin/bash

# Submit all ARGs-OAP jobs
sbatch run_args_oap_bison.sh
sbatch run_args_oap_cattle.sh
sbatch run_args_oap_chicken.sh
sbatch run_args_oap_human.sh
sbatch run_args_oap_flooding.sh
sbatch run_args_oap_lake.sh
sbatch run_args_oap_lake_testing.sh
sbatch run_args_oap_sewage_eff.sh
sbatch run_args_oap_sewage_inf.sh
sbatch run_args_oap_swine.sh
