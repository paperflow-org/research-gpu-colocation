#!/bin/bash
# CPU job: submits the 30 runs of the rule replica-gain (3 models x 2 cards x 5 repeats) to `sharing` as its limits
# allow (4 submitted, 2 running per user), at most 2 queued per card so that a busy card does not hold up the other.
# A run with a "done" file or a job already queued is skipped; a run that ends without "done" is not resubmitted by the
# same driver, so restarting the driver retries it.
#SBATCH -J coloc-drive
#SBATCH -p short
#SBATCH -c 1
#SBATCH --mem=1G
#SBATCH -t 2-00:00:00
set -uo pipefail
export HPC_ROOT=${HPC_ROOT:?}; export CODE_COMMIT=${CODE_COMMIT:?}
W=$HPC_ROOT/research-gpu-colocation; CODE=$W/h006
# the driver's own job settings must not leak into the jobs it submits
for v in ${!SLURM_@} ${!SBATCH_@}; do unset "$v"; done
mkdir -p "$W/out/h006/logs"

declare -A todo
for r in 1 2 3 4 5; do for card in l40s h200; do for m in text image asr; do todo[$card]+="$m:$r "; done; done; done
is_done() { compgen -G "$W/out/h006/$1-*/done" > /dev/null; }

while [ -n "${todo[l40s]// }${todo[h200]// }" ]; do
  for card in l40s h200; do
    queue=$(squeue -h -u "$USER" -p sharing -o %j) || continue
    for unit in ${todo[$card]}; do
      m=${unit%:*} r=${unit#*:} name=h006-$card-${unit%:*}-r${unit#*:}
      if is_done "$card-$m-r$r" || grep -qx "$name" <<< "$queue"; then todo[$card]=${todo[$card]/"$unit "/}; continue; fi
      [ "$(grep -c . <<< "$queue")" -lt 4 ] && [ "$(grep -c "^h006-$card-" <<< "$queue")" -lt 2 ] || break
      id=$(sbatch --parsable -J "$name" --gres="gpu:$card:1" -o "$W/out/h006/logs/%x-%j.out" \
        --export=ALL,MODEL="$m",CARD="$card",REP="$r" "$CODE/total.sbatch") || break
      echo "$(date -Is) $id $name" | tee -a "$W/out/h006/jobs.txt"
      todo[$card]=${todo[$card]/"$unit "/}
      queue+=$'\n'$name
    done
  done
  sleep 60
done
echo "all runs submitted $(date -Is)"
