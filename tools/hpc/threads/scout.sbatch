#!/bin/bash
# CPU job: waits for a reboot of an rtx6000 node where CUDA failed to start, and moves the queued A/B runs there.
# While the smoke job (SMOKE) is still pending, it reads the boot time of each node in NODES. When one changes, a tiny
# job checks cuInit on that node; if it passes, SMOKE and its driver (DRIVER) are cancelled and submitted again for that
# node, so every run of both arms stays on one node. It does nothing once SMOKE has started.
#SBATCH -J coloc-scout
#SBATCH -p short
#SBATCH -c 1
#SBATCH --mem=1G
#SBATCH -t 2-00:00:00
set -uo pipefail
export HPC_ROOT=${HPC_ROOT:?} CODE_COMMIT=${CODE_COMMIT:?}; SMOKE=${SMOKE:?} DRIVER=${DRIVER:?}; NODES=${NODES:-d4075 d4078}
W=$HPC_ROOT/research-gpu-colocation; PY=$HPC_ROOT/venvs/colocation/bin/python
# this job's own settings must not leak into the jobs it submits
for v in ${!SLURM_@} ${!SBATCH_@}; do unset "$v"; done
module load python/3.13.5
cd "$W/threads" || exit 1
boot() { scontrol show node "$1" | grep -o 'BootTime=[^ ]*'; }
pending() { [ "$(squeue -h -j "$SMOKE" -o %T)" = PENDING ]; }

declare -A at
for n in $NODES; do at[$n]=$(boot "$n"); echo "$(date -Is) $n ${at[$n]}"; done
while pending; do
  for n in $NODES; do
    now=$(boot "$n")
    { [ -n "$now" ] && [ "$now" != "${at[$n]}" ]; } || continue
    echo "$(date -Is) $n rebooted: $now"
    if ! sbatch --wait -J coloc-cuinit -p sharing --nodelist="$n" --gres=gpu:rtx6000:1 -c 2 --mem=8G -t 00:05:00 \
         -o "$W/out/smoke/cuinit-$n-%j.log" --wrap "module load python/3.13.5 && $PY -c 'import ctypes, sys; sys.exit(1 if ctypes.CDLL(\"libcuda.so.1\").cuInit(0) else 0)'"; then
      echo "$(date -Is) $n still fails"; at[$n]=$now; continue
    fi
    pending || break
    scancel "$SMOKE" "$DRIVER"
    export CARD=pro6000 PAIR_SBATCH="--gres=gpu:rtx6000:1 --nodelist=$n" MAXQ=2
    smoke=$(ARM=limited REP=1 SETTINGS=1x4,2x1,8x1 sbatch --parsable $PAIR_SBATCH -t 00:30:00 -o "$W/out/smoke/pro6000-%j.out" pair.sbatch) || exit 1
    drv=$(sbatch --parsable --dependency=afterok:"$smoke" --kill-on-invalid-dep=yes -o "$W/out/pair-logs/drive-%j.out" drive-pair.sbatch) || exit 1
    echo "$(date -Is) moved to $n: smoke $smoke driver $drv"
    exit 0
  done
  sleep 600
done
echo "$(date -Is) smoke $SMOKE is no longer pending, nothing to move"
