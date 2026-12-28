#!/bin/bash
# CPU job: submits the 10 runs of pair.sbatch (2 arms x 5 repeats) to `sharing` within its limits (4 submitted, 2
# running per user), the arms taking turns. A run with a "done" file or a job already queued is skipped.
# CARD names the card as in the run folders; PAIR_SBATCH holds extra sbatch options; MAXQ caps the jobs queued at
# once, to leave room in the partition for other work.
#SBATCH -J coloc-pair-drive
#SBATCH -p short
#SBATCH -c 1
#SBATCH --mem=1G
#SBATCH -t 2-00:00:00
set -uo pipefail
export HPC_ROOT=${HPC_ROOT:?}; export CODE_COMMIT=${CODE_COMMIT:?}; export CARD=${CARD:-a5000}
PAIR_SBATCH=${PAIR_SBATCH:-}; MAXQ=${MAXQ:-4}
W=$HPC_ROOT/research-gpu-colocation; CODE=$W/threads
# the driver's own job settings must not leak into the jobs it submits
for v in ${!SLURM_@} ${!SBATCH_@}; do unset "$v"; done
mkdir -p "$W/out/pair-default" "$W/out/pair-limited" "$W/out/pair-logs"

todo=()
for r in 1 2 3 4 5; do todo+=("default:$r" "limited:$r"); done
while [ ${#todo[@]} -gt 0 ]; do
  queue=$(squeue -h -u "$USER" -p sharing -o %j) || { sleep 60; continue; }
  left=()
  for unit in "${todo[@]}"; do
    arm=${unit%:*} r=${unit#*:} name=pair-${unit%:*}-r${unit#*:}
    if compgen -G "$W/out/pair-$arm/$CARD-asr-r$r-*/done" > /dev/null || grep -qx "$name" <<< "$queue"; then continue; fi
    if [ ${#left[@]} -eq 0 ] && [ "$(grep -c . <<< "$queue")" -lt "$MAXQ" ] &&
       id=$(sbatch --parsable $PAIR_SBATCH -J "$name" -o "$W/out/pair-logs/%x-%j.out" --export=ALL,ARM="$arm",REP="$r" "$CODE/pair.sbatch"); then
      echo "$(date -Is) $id $name" | tee -a "$W/out/pair-jobs.txt"; queue+=$'\n'$name
    else
      left+=("$unit")
    fi
  done
  todo=("${left[@]}")
  sleep 60
done
echo "all runs submitted $(date -Is)"
