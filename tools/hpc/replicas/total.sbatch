#!/bin/bash
# GPU job: every setting of one model processes the same 256 samples under MPS; MODEL = text, image or asr.
# A setting is "processes batch". One job holds one model, so all its settings run on the same node.
#SBATCH -J coloc-total
#SBATCH -p sharing
#SBATCH --gres=gpu:l40s:1
#SBATCH -c 16
#SBATCH --mem=96G
#SBATCH -t 00:59:00
set -uo pipefail
R=${HPC_ROOT:?}; export W=$R/research-gpu-colocation; MODEL=${MODEL:?}
module load python/3.13.5
export HF_HOME=$W/hf-cache HF_HUB_OFFLINE=1 CLOSED_S=0 OPEN_S=0 TOTAL=256
PY=$R/venvs/colocation/bin/python
UUID=$(nvidia-smi -i "${CUDA_VISIBLE_DEVICES%%,*}" --query-gpu=uuid --format=csv,noheader)
O=$W/out/total-$MODEL-$SLURM_JOB_ID; mkdir -p "$O"
echo "node $(hostname) model $MODEL samples $TOTAL cpus $SLURM_CPUS_PER_TASK"; nvidia-smi -i "$UUID" --query-gpu=name,driver_version,memory.total,memory.used --format=csv

export CUDA_MPS_PIPE_DIRECTORY=/tmp/mps-pipe-$SLURM_JOB_ID CUDA_MPS_LOG_DIRECTORY=$O/mps-log
trap 'echo quit | nvidia-cuda-mps-control >/dev/null 2>&1; rm -rf "$CUDA_MPS_PIPE_DIRECTORY"' EXIT
nvidia-cuda-mps-control -d || { echo "MPS daemon failed to start"; exit 3; }

failed=0
condition() {  # replicas batch
  local n=$1 b=$2 label="$MODEL replicas=$1 batch=$2" d=$O/$MODEL-n$1-b$2 pids=() i began smi
  mkdir -p "$d"; began=$(date +%s.%N)
  for ((i = 0; i < n; i++)); do
    "$PY" "$W/replicas/worker.py" "$MODEL" "$d" "$i" "$b" > "$d/r$i.log" 2>&1 & pids+=($!)
  done
  while [ "$(ls "$d"/*.ready 2>/dev/null | wc -l)" -lt "$n" ]; do
    for p in "${pids[@]}"; do kill -0 "$p" 2>/dev/null || { echo "FAILED $label while loading"; grep -h -m2 -i 'error' "$d"/*.log; failed=1; kill "${pids[@]}" 2>/dev/null; wait "${pids[@]}"; return; }; done
    sleep 1
  done
  "$PY" -c 'import sys, time; print(round(time.time() - float(sys.argv[1]), 1))' "$began" > "$d/load_s"
  "$PY" -c 'import time; print(time.time() + 3)' > "$d/go.tmp"; mv "$d/go.tmp" "$d/go"
  sleep 3; nvidia-smi -i "$UUID" --query-gpu=utilization.gpu,utilization.memory,memory.used,power.draw --format=csv,noheader,nounits -l 1 > "$d/closed.smi" & smi=$!
  local bad=0
  for p in "${pids[@]}"; do wait "$p" || bad=1; done
  kill "$smi" 2>/dev/null; wait "$smi" 2>/dev/null
  if [ "$bad" = 1 ]; then echo "FAILED $label"; grep -h -m2 -i 'error' "$d"/*.log; failed=1; return; fi
  "$PY" "$W/replicas/summarize.py" "$d" "$label"
}
# replicas at batch 1, one batched instance, then batched replicas
for s in "1 1" "2 1" "4 1" "8 1" "1 4" "1 8" "1 16" "1 32" "2 4" "2 8" "2 16" "4 2"; do condition $s; done
echo "done $(date -Is) failed=$failed"
exit $failed
