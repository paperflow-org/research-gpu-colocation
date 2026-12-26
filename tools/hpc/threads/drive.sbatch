#!/bin/bash
# CPU job: submits the 10 thread-limited runs (2 cards x 5 repeats) to `sharing` within its limits (4 submitted, 2
# running per user), at most 2 queued per card so that a busy card does not hold up the other. A run with a "done" file
# or a job already queued is skipped.
#SBATCH -J coloc-thr-drive
#SBATCH -p short
#SBATCH -c 1
#SBATCH --mem=1G
#SBATCH -t 2-00:00:00
set -uo pipefail
export HPC_ROOT=${HPC_ROOT:?}; export CODE_COMMIT=${CODE_COMMIT:?}
W=$HPC_ROOT/research-gpu-colocation; CODE=$W/threads
# the driver's own job settings must not leak into the jobs it submits
for v in ${!SLURM_@} ${!SBATCH_@}; do unset "$v"; done
mkdir -p "$W/out/threads/logs"

declare -A todo=([l40s]="1 2 3 4 5 " [h200]="1 2 3 4 5 ")
while [ -n "${todo[l40s]// }${todo[h200]// }" ]; do
  for card in l40s h200; do
    queue=$(squeue -h -u "$USER" -p sharing -o %j) || continue
    for r in ${todo[$card]}; do
      name=thr-$card-r$r
      if compgen -G "$W/out/threads/$card-asr-r$r-*/done" > /dev/null || grep -qx "$name" <<< "$queue"; then
        todo[$card]=${todo[$card]/"$r "/}; continue
      fi
      [ "$(grep -c . <<< "$queue")" -lt 4 ] && [ "$(grep -c "^thr-$card-" <<< "$queue")" -lt 2 ] || break
      id=$(sbatch --parsable -J "$name" --gres="gpu:$card:1" -o "$W/out/threads/logs/%x-%j.out" \
        --export=ALL,CARD="$card",REP="$r" "$CODE/total.sbatch") || break
      echo "$(date -Is) $id $name" | tee -a "$W/out/threads/jobs.txt"
      todo[$card]=${todo[$card]/"$r "/}
      queue+=$'\n'$name
    done
  done
  sleep 60
done
echo "all runs submitted $(date -Is)"
