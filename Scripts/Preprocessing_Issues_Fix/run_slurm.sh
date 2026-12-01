#!/bin/bash
# preprocessing_fixed.py на кластере: по массиву заданий Slurm на каждый набор данных, одно задание = одна запись.
# Правила кластера: /mnt/truenas/data_d2/Global-Sys-Data/AI_Skills/Cluster-Infrastructure(with_slurm).md
#   - записи независимы, каждой нужно несколько ядер и ~10 ГБ памяти, MPI не нужен -> отдельные задания на
#     одной ноде, Slurm сам раскладывает их по свободным ядрам нод lpm-server-0/2/3 (разделы 6, 8.2);
#   - всё в контейнере multitask-env.sif (на нодах нет научного Python, раздел 4), файлы — под /mnt/truenas;
#   - сетевое хранилище даёт ~100 МБ/с на ноду (измерено 30.11.2026: три ноды одновременно по 105–110 МБ/с),
#     поэтому чтение и запись — не больше IO_SLOTS одновременно на ноду (preprocessing_fixed.io_slot).
# Наборы отправляются по порядку; у заданий раньше отправленного набора приоритет (FIFO).
#
# Запуск на логин-ноде lpm-server-0, из любой папки:
#   Scripts/Preprocessing_Issues_Fix/run_slurm.sh Datasets/Data Datasets/Data_Anonimized
# Переменные: CPUS (4 на задание), MEM (12G), IO_SLOTS (2), EXCL (по умолчанию — ноды не в работе).
# Результат: Generated/Preprocessed_Fixed/<имя набора>/; логи, список записей и manifest.txt — в его _slurm/.
# Следить: squeue -u $USER; отменить: scancel <job>.
set -euo pipefail
REPO=/mnt/truenas/data_d1/EEG-Visual-Experiment
HERE=Scripts/Preprocessing_Issues_Fix
IMG=/mnt/truenas/data_d2/Global-Sys-Data/Apptainer_Containers/multitask-env.sif
PY=/opt/conda/envs/science/bin/python
CPUS=${CPUS:-4}; MEM=${MEM:-12G}; export IO_SLOTS=${IO_SLOTS:-2}
OTHER=$(sinfo -h -N -o %N | sort -u | grep -vxE 'lpm-server-(0|2|3)' | paste -sd, -)
EXCL=${EXCL-$OTHER}
cd "$REPO"

manifests=()
for ROOT in "$@"; do
    NAME=$(basename "$ROOT")
    OUT=Generated/Preprocessed_Fixed/$NAME
    LOG=$OUT/_slurm
    mkdir -p "$LOG"
    apptainer exec -B /mnt/truenas:/mnt/truenas "$IMG" "$PY" -c "import sys; sys.path.insert(0, '$HERE'); \
import preprocessing_fixed as pf; print('\n'.join(pf.all_recordings('$ROOT')))" > "$LOG/recordings.txt"
    N=$(wc -l < "$LOG/recordings.txt")
    JOB=$(sbatch --parsable -p compute ${EXCL:+--exclude=$EXCL} -J "prep_$NAME" -c "$CPUS" --mem="$MEM" \
          -t 1:00:00 --array=0-$((N - 1)) -D "$REPO" -o "$LOG/%A_%a.log" \
          "$HERE/slurm_task.sh" "$ROOT" "$OUT" "$LOG/recordings.txt")
    echo "$NAME: job $JOB, $N recordings -> $OUT"
    {
        echo "date: $(date -Is)"
        echo "job: $JOB"
        echo "root: $ROOT"
        echo "out: $OUT"
        echo "recordings: $N ($LOG/recordings.txt)"
        echo "sbatch: -p compute --exclude=$EXCL -c $CPUS --mem=$MEM -t 1:00:00 --array=0-$((N - 1)) (IO_SLOTS=$IO_SLOTS)"
        echo "image: $IMG"
        echo "apptainer: $(apptainer --version)"
    } > "$LOG/manifest.txt"
    manifests+=("$LOG/manifest.txt")
done
SHA=$(sha256sum "$IMG" | cut -d' ' -f1)
for m in "${manifests[@]}"; do echo "image sha256: $SHA" >> "$m"; done
echo "image sha256: $SHA"
