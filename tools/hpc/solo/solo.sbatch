#!/bin/bash
# GPU job: profile each model alone. Submit with --gres gpu:<type>:1.
#SBATCH -J coloc-solo
#SBATCH -p sharing
#SBATCH --gres=gpu:l40s:1
#SBATCH -c 8
#SBATCH --mem=48G
#SBATCH -t 00:45:00
set -uo pipefail
R=${HPC_ROOT:?}; export W=$R/research-gpu-colocation
module load python/3.13.5
export HF_HOME=$W/hf-cache HF_HUB_OFFLINE=1
export GPU_UUID=$(nvidia-smi -i "${CUDA_VISIBLE_DEVICES%%,*}" --query-gpu=uuid --format=csv,noheader)
O=$W/out/solo-$SLURM_JOB_ID; mkdir -p "$O"
echo "node $(hostname)"
nvidia-smi -i "$GPU_UUID" --query-gpu=name,driver_version,memory.total,memory.used --format=csv
failed=0
for m in text image asr; do
  "$R/venvs/colocation/bin/python" "$W/solo/solo_profile.py" "$m" "$O/$m.json" || { echo "FAILED $m"; failed=1; }
done
exit $failed
