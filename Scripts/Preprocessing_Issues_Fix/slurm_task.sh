#!/bin/bash
# Одно задание массива Slurm = одна запись. Отправляется из run_slurm.sh (sbatch), сам по себе не запускается.
# Аргументы: <root> <out> <файл со списком записей>; запись = строка номер SLURM_ARRAY_TASK_ID + 1.
set -euo pipefail
ROOT=$1; OUT=$2; LIST=$3
REC=$(sed -n "$((SLURM_ARRAY_TASK_ID + 1))p" "$LIST")
IMG=/mnt/truenas/data_d2/Global-Sys-Data/Apptainer_Containers/multitask-env.sif
export OMP_NUM_THREADS=$SLURM_CPUS_PER_TASK OPENBLAS_NUM_THREADS=$SLURM_CPUS_PER_TASK MKL_NUM_THREADS=$SLURM_CPUS_PER_TASK
echo "$(date -Is) $(hostname) job=${SLURM_ARRAY_JOB_ID}_${SLURM_ARRAY_TASK_ID} rec=$REC cpus=$SLURM_CPUS_PER_TASK"
apptainer exec -B /mnt/truenas:/mnt/truenas "$IMG" /opt/conda/envs/science/bin/python \
    Scripts/Preprocessing_Issues_Fix/preprocessing_fixed.py --root "$ROOT" --out "$OUT" --jobs 1 \
    --io-slots "${IO_SLOTS:-2}" "$REC"
echo "$(date -Is) done"
