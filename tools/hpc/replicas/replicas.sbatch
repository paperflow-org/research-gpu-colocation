#!/bin/bash
# GPU job: replicas of one model on one card. MODE = off (time slicing), mps, mpssplit (MPS, thread limit 100/N), each
# with 1 to 8 replicas at batch 1; or split (MPS), one batched instance against replicas that each batch.
#SBATCH -J coloc-replicas
#SBATCH -p sharing
#SBATCH --gres=gpu:l40s:1
#SBATCH -c 16
#SBATCH --mem=96G
#SBATCH -t 00:55:00
set -uo pipefail
R=${HPC_ROOT:?}; export W=$R/research-gpu-colocation; MODE=${MODE:?}
module load python/3.13.5
export HF_HOME=$W/hf-cache HF_HUB_OFFLINE=1 CLOSED_S=40 OPEN_S=60
PY=$R/venvs/colocation/bin/python
UUID=$(nvidia-smi -i "${CUDA_VISIBLE_DEVICES%%,*}" --query-gpu=uuid --format=csv,noheader)
O=$W/out/replicas-$MODE-$SLURM_JOB_ID; mkdir -p "$O"
echo "node $(hostname) mode $MODE cpus $SLURM_CPUS_PER_TASK"; nvidia-smi -i "$UUID" --query-gpu=name,driver_version,memory.total,memory.used --format=csv

if [ "$MODE" != off ]; then
  export CUDA_MPS_PIPE_DIRECTORY=/tmp/mps-pipe-$SLURM_JOB_ID CUDA_MPS_LOG_DIRECTORY=$O/mps-log
  trap 'echo quit | nvidia-cuda-mps-control >/dev/null 2>&1; rm -rf "$CUDA_MPS_PIPE_DIRECTORY"' EXIT
  nvidia-cuda-mps-control -d || { echo "MPS daemon failed to start"; exit 3; }
fi

failed=0
condition() {  # model replicas batch
  local m=$1 n=$2 b=$3 label="$1 replicas=$2 batch=$3" d=$O/$1-n$2-b$3 limit=100 pids=() i
  mkdir -p "$d"
  [ "$MODE" = mpssplit ] && limit=$((100 / n))
  for ((i = 0; i < n; i++)); do
    CUDA_MPS_ACTIVE_THREAD_PERCENTAGE=$limit "$PY" "$W/replicas/worker.py" "$m" "$d" "$i" "$b" > "$d/r$i.log" 2>&1 & pids+=($!)
  done
  while [ "$(ls "$d"/*.ready 2>/dev/null | wc -l)" -lt "$n" ]; do
    for p in "${pids[@]}"; do kill -0 "$p" 2>/dev/null || { echo "FAILED $label while loading"; grep -h -m2 -i 'error' "$d"/*.log; failed=1; kill "${pids[@]}" 2>/dev/null; wait "${pids[@]}"; return; }; done
    sleep 1
  done
  "$PY" -c 'import time; print(time.time() + 3)' > "$d/go.tmp"; mv "$d/go.tmp" "$d/go"
  sleep 3; timeout "$CLOSED_S" nvidia-smi -i "$UUID" --query-gpu=utilization.gpu,utilization.memory,memory.used,power.draw --format=csv,noheader,nounits -l 1 > "$d/closed.smi"
  for p in "${pids[@]}"; do wait "$p" || { echo "FAILED $label"; grep -h -m2 -i 'error' "$d"/*.log; failed=1; }; done
  "$PY" "$W/replicas/summarize.py" "$d" "$label"
}
for m in text image asr; do
  if [ "$MODE" = split ]; then
    # total in flight 4 and 8: one instance with that batch, or replicas that share it
    for s in "1 4" "1 8" "2 4" "4 2"; do condition "$m" $s; done
  else
    for n in 1 2 4 8; do condition "$m" "$n" 1; done
  fi
done
echo "done $(date -Is) failed=$failed"
exit $failed
