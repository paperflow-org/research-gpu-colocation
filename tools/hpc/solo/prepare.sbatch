#!/bin/bash
# CPU job: build the study environment, download the three models and cut the ASR clips.
#SBATCH -J coloc-prepare
#SBATCH -p short
#SBATCH -c 4
#SBATCH --mem=16G
#SBATCH -t 00:40:00
set -euo pipefail
R=${HPC_ROOT:?}; W=$R/research-gpu-colocation; V=$R/venvs/colocation
module load python/3.13.5
mkdir -p "$W/clips"
if [ ! -x "$V/bin/python" ]; then
  python -m venv "$V"
  # torch and transformers come from the existing environment, which is not modified
  echo "$R/venvs/comfy/lib/python3.13/site-packages" > "$V/lib/python3.13/site-packages/base.pth"
fi
"$V/bin/python" -m pip install -q --no-deps diffusers==0.43.0
"$V/bin/python" -c 'import diffusers, transformers, torch; from diffusers import StableDiffusionPipeline; print("diffusers", diffusers.__version__, "transformers", transformers.__version__, "torch", torch.__version__)'
HF_HOME="$W/hf-cache" "$V/bin/python" - <<'PY'
from huggingface_hub import snapshot_download as get
print(get("Qwen/Qwen3-1.7B", revision="70d244cc86ccca08cf5af4e1e306ecf908b1ad5e", allow_patterns=["*.json", "*.txt", "*.safetensors"]))
print(get("openai/whisper-large-v3-turbo", revision="41f01f3fe87f28c78e2fbf8b568835947dd65ed9", allow_patterns=["*.json", "*.txt", "model.safetensors"]))
print(get("stable-diffusion-v1-5/stable-diffusion-v1-5", revision="451f4fe16113bff5a5d2269ed5ad43b0592e9a14", allow_patterns=[
    "model_index.json", "scheduler/*", "tokenizer/*", "feature_extractor/*", "text_encoder/config.json", "text_encoder/model.fp16.safetensors",
    "unet/config.json", "unet/diffusion_pytorch_model.fp16.safetensors", "vae/config.json", "vae/diffusion_pytorch_model.fp16.safetensors"]))
PY
# eight 30 s clips from one argument recording of the ASR study (U.S. Supreme Court, 23-1345)
# (the FFmpeg module conflicts with the python module, so it is loaded alone in a subshell)
(
  module purge
  module load FFmpeg/7.1.1
  for i in 0 1 2 3 4 5 6 7; do
    ffmpeg -nostdin -loglevel error -y -ss $((120 + i * 300)) -t 30 -i "$R/asr-time-compression/audio/23-1345.mp3" -ac 1 -ar 16000 -f f32le "$W/clips/c$i.f32"
  done
)
ls -l "$W/clips"; du -sh "$W/hf-cache"
