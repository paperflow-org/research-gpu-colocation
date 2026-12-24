#!/bin/bash
#SBATCH -J coloc-probe
#SBATCH -p sharing
#SBATCH --gres=gpu:l40s:1
#SBATCH -c 8
#SBATCH --mem=32G
#SBATCH -t 00:15:00
set -uo pipefail
ROOT=${HPC_ROOT:?}; WORK=${WORK:?}
module load python/3.13.5
source "$ROOT/venvs/comfy/bin/activate"
mkdir -p "$WORK"; cd "$WORK"; cp ../bench.py .
G=${CUDA_VISIBLE_DEVICES%%,*}
UUID=$(nvidia-smi -i "$G" --query-gpu=uuid --format=csv,noheader)
ORIG=$CUDA_VISIBLE_DEVICES
cuda_ok() { python -c 'import torch; torch.ones(1, device="cuda").add_(1); torch.cuda.synchronize()' >/dev/null 2>&1; }
echo "CUDA_VISIBLE_DEVICES from Slurm: $ORIG"; ls /dev/nvidia* | tr '\n' ' '; echo
if cuda_ok; then echo "cuda works with the Slurm value"
elif CUDA_VISIBLE_DEVICES=$UUID cuda_ok; then echo "cuda works with the UUID"; export CUDA_VISIBLE_DEVICES=$UUID
else echo "cuda does not initialise on $(hostname)"; python -c 'import ctypes; print("cuInit returned", ctypes.CDLL("libcuda.so.1").cuInit(0))'; nvidia-smi -q -i "$UUID" | grep -iE -A3 'fabric|confidential|virtualization mode|MIG mode|GSP'; python -c 'import torch; torch.ones(1, device="cuda")' 2>&1 | tail -3; exit 3; fi
smi() { nvidia-smi -i "$UUID" "$@"; }

echo "== host"; hostname; lscpu | grep -E 'Model name|^CPU\(s\)'; echo "cpus allocated: $SLURM_CPUS_PER_TASK"
echo "== gpu"
smi --query-gpu=name,memory.total,memory.used,driver_version,compute_mode,mig.mode.current,power.limit,clocks.max.memory,clocks.max.sm,pcie.link.gen.max,pcie.link.width.max --format=csv
smi | head -4 | grep -i cuda
echo "other processes: $(smi --query-compute-apps=pid,used_memory --format=csv,noheader | wc -l)"
echo "== counter permissions"
grep -E 'RestrictProfiling|RmProfiling' /proc/driver/nvidia/params || echo "param not readable"
for t in nvidia-cuda-mps-control dcgmi nv-hostengine; do echo "$t: $(command -v $t || echo missing)"; done
echo "== dmon"; nvidia-smi dmon -i "$UUID" -s pucm -c 2
echo "== gpm"; nvidia-smi dmon -i "$UUID" --gpm-metrics 2,3,10 -c 2 2>&1 | head -8

now() { date +%s.%N; }
sample() { local s; for s in 1 2 3 4 5; do sleep 1.2; smi --query-gpu=utilization.gpu,utilization.memory,power.draw,memory.used --format=csv,noheader; done; }
pair() {  # label kind1 [kind2]
  local label=$1; shift
  local t; t=$(python -c 'import time; print(time.time()+25)')
  local i=0 pids=()
  rm -f r*.json r*.err
  for k in "$@"; do python bench.py "$k" "$t" 10 > "r$i.json" 2> "r$i.err" & pids+=($!); i=$((i+1)); done
  sleep 27
  sample > smi.txt
  if [ "$label" = "on/light+bw" ] || [ "$label" = "off/light+bw" ]; then
    echo "gpm under load:"; nvidia-smi dmon -i "$UUID" --gpm-metrics 2,3,10 -c 2 2>&1 | head -6
  fi
  wait "${pids[@]}"
  for ((j=0; j<i; j++)); do echo "RESULT $label $(cat r$j.json)"; [ -s r$j.json ] || tail -3 r$j.err; done
  echo "SMI $label (util.gpu, util.mem, power, mem.used):"; sed -n '2,4p' smi.txt
}
suite() {
  local m=$1
  for k in light bw heavy; do pair "$m/$k" "$k"; done
  pair "$m/light+light" light light
  pair "$m/light+bw" light bw
  pair "$m/light+heavy" light heavy
  pair "$m/heavy+heavy" heavy heavy
  pair "$m/bw+bw" bw bw
}
echo "== without MPS"; suite off

export CUDA_MPS_PIPE_DIRECTORY=/tmp/mps-pipe-$SLURM_JOB_ID CUDA_MPS_LOG_DIRECTORY=$WORK/mps-log-$SLURM_JOB_ID
trap 'echo quit | nvidia-cuda-mps-control >/dev/null 2>&1; rm -rf "$CUDA_MPS_PIPE_DIRECTORY"' EXIT
echo "== with MPS"
if nvidia-cuda-mps-control -d; then
  echo "MPS daemon started"; suite on
  echo "mps servers: $(echo get_server_list | nvidia-cuda-mps-control)"
  tail -5 "$CUDA_MPS_LOG_DIRECTORY/control.log"
else
  echo "MPS daemon failed to start"
fi
if [ -S "$CUDA_MPS_PIPE_DIRECTORY/control" ] || pgrep -u "$USER" -f nvidia-cuda-mps-control >/dev/null; then
  echo "== with MPS, each client limited to 50% of the SMs"
  export CUDA_MPS_ACTIVE_THREAD_PERCENTAGE=50
  for c in "light" "light light" "light bw" "light heavy" "heavy heavy"; do pair "on50/${c// /+}" $c; done
fi
echo "done $(date -Is)"
