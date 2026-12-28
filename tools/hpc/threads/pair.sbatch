#!/bin/bash
# GPU job: one speech recognition run on a further card of `sharing` (CARD, an RTX A5000 unless set; pro6000 with
# --gres=gpu:rtx6000:1 for the RTX PRO 6000), with the CPU
# threads of each process either left as in the runs of data/D-001 (ARM=default) or limited to 16/n for a setting with n
# processes (ARM=limited). D-001 has no run on this card, so both arms are collected on it and compared with each other.
# Otherwise it is tools/hpc/threads/total.sbatch; worker.py and summarize.py are the same files.
# REP = the repeat, 1 to 5. SETTINGS="1x4,2x1" runs only those, into out/smoke, which is never study data.
#SBATCH -J coloc-pair
#SBATCH -p sharing
#SBATCH --gres=gpu:a5000:1
#SBATCH -c 16
#SBATCH --mem=96G
#SBATCH -t 00:59:00
set -uo pipefail
R=${HPC_ROOT:?}; export W=$R/research-gpu-colocation; MODEL=asr; CARD=${CARD:-a5000}; REP=${REP:?}; ARM=${ARM:?}
case $ARM in default|limited) ;; *) echo "ARM is default or limited"; exit 2 ;; esac
CODE=${CODE:-$W/threads}
module load python/3.13.5
export HF_HOME=$W/hf-cache HF_HUB_OFFLINE=1 CLOSED_S=0 OPEN_S=0 TOTAL=256
PY=$R/venvs/colocation/bin/python
UUID=$(nvidia-smi -i "${CUDA_VISIBLE_DEVICES%%,*}" --query-gpu=uuid --format=csv,noheader)
GPU=$(nvidia-smi -i "$UUID" --query-gpu=name --format=csv,noheader)
G=${GPU,,}; case "${G// /}" in *"$CARD"*) ;; *) echo "asked for $CARD, got $GPU"; exit 4 ;; esac

kind=pair-$ARM; [ -n "${SETTINGS:-}" ] && kind=smoke
O=$W/out/$kind/$CARD-$MODEL-r$REP-$SLURM_JOB_ID; mkdir -p "$O"
all=1x1,1x2,1x4,1x8,1x16,1x32,2x1,2x2,2x4,2x8,2x16,4x1,4x2,8x1
order=$("$PY" -c 'import random, sys; s = sys.argv[1].split(","); random.Random(int(sys.argv[2])).shuffle(s); print(*s)' "${SETTINGS:-$all}" "$REP")
{
  echo "job $SLURM_JOB_ID node $(hostname) card $CARD model $MODEL repeat $REP samples $TOTAL cpus $SLURM_CPUS_PER_TASK"
  echo "started $(date -Is) commit ${CODE_COMMIT:-unknown}"
  echo "order $order"
  echo "arm $ARM"
  nvidia-smi -i "$UUID" --query-gpu=name,driver_version,memory.total,memory.used --format=csv,noheader
  "$PY" -c 'import sys, torch, transformers, diffusers; print("python", sys.version.split()[0], "torch", torch.__version__, "transformers", transformers.__version__, "diffusers", diffusers.__version__)'
  (cd "$CODE" && sha256sum total.sbatch pair.sbatch worker.py summarize.py)
  # what the runs of D-001 had: whatever the job environment sets, and torch's own default
  echo "job environment: $(env | grep -E '_NUM_THREADS=' | sort | tr '\n' ' ')"
  "$PY" -c 'import os, torch; print("default torch threads", torch.get_num_threads(), "cores visible", len(os.sched_getaffinity(0)))'
  for n in 1 2 4 8; do
    OMP_NUM_THREADS=$((16 / n)) MKL_NUM_THREADS=$((16 / n)) "$PY" -c 'import sys, torch; print("processes", sys.argv[1], "torch threads per process", torch.get_num_threads())' "$n"
  done
} | tee "$O/run.txt"

export CUDA_MPS_PIPE_DIRECTORY=/tmp/mps-pipe-$SLURM_JOB_ID CUDA_MPS_LOG_DIRECTORY=$O/mps-log
trap 'echo quit | nvidia-cuda-mps-control >/dev/null 2>&1; rm -rf "$CUDA_MPS_PIPE_DIRECTORY"' EXIT
nvidia-cuda-mps-control -d || { echo "MPS daemon failed to start"; exit 3; }

failed=()
fail() {  # setting, directory, what
  local why; why=$(grep -h -m2 -i -E 'error|out of memory' "$2"/*.log)
  echo "FAILED $MODEL $1 $3: $why" | tee -a "$O/failed.txt"; failed+=("$1")
}
condition() {  # setting
  local n=${1%x*} b=${1#*x} d pids=() i began smi bad=0
  local t=$((16 / n)) limit=()
  [ "$ARM" = limited ] && limit=(OMP_NUM_THREADS=$t MKL_NUM_THREADS=$t OPENBLAS_NUM_THREADS=$t RAYON_NUM_THREADS=$t)
  local label="$MODEL replicas=$n batch=$b"
  d=$O/$MODEL-n$n-b$b; mkdir -p "$d"; began=$(date +%s.%N)
  for ((i = 0; i < n; i++)); do
    env "${limit[@]}" "$PY" "$CODE/worker.py" "$MODEL" "$d" "$i" "$b" > "$d/r$i.log" 2>&1 & pids+=($!)
  done
  while [ "$(ls "$d"/*.ready 2>/dev/null | wc -l)" -lt "$n" ]; do
    for p in "${pids[@]}"; do kill -0 "$p" 2>/dev/null || { fail "$1" "$d" "while loading"; kill "${pids[@]}" 2>/dev/null; wait "${pids[@]}"; return; }; done
    sleep 1
  done
  "$PY" -c 'import sys, time; print(round(time.time() - float(sys.argv[1]), 1))' "$began" > "$d/load_s"
  "$PY" -c 'import time; print(time.time() + 3)' > "$d/go.tmp"; mv "$d/go.tmp" "$d/go"
  sleep 3; nvidia-smi -i "$UUID" --query-gpu=utilization.gpu,utilization.memory,memory.used,power.draw --format=csv,noheader,nounits -l 1 > "$d/closed.smi" & smi=$!
  for p in "${pids[@]}"; do wait "$p" || bad=1; done
  kill "$smi" 2>/dev/null; wait "$smi" 2>/dev/null
  if [ "$bad" = 1 ]; then fail "$1" "$d" "while serving"; return; fi
  grep -l profiler_error "$d"/r*.json 2>/dev/null && echo "PROFILER FAILED $label" | tee -a "$O/failed.txt"
  "$PY" "$CODE/summarize.py" "$d" "$label" | tee -a "$O/results.txt"
}
for s in $order; do condition "$s"; done
# "done" marks a job that reached the end; a failed setting is listed in it and in failed.txt
echo "done $(date -Is) failed=${#failed[@]} ${failed[*]-}" | tee "$O/done"
[ ${#failed[@]} = 0 ]
