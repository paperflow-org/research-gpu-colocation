## ps-1

Batching and running several processes are two ways to fill a GPU that one small model leaves partly idle. We asked whether the GPU busy share of the best single batched instance tells in advance when several processes pay off. The prediction, fixed before the data was collected, was that several processes under NVIDIA Multi-Process Service (MPS) serve at least {{literal: 1.2}} times as much within a latency limit where that share is low, and at most {{literal: 1.05}} times as much where it is high. We tested text generation, image generation and speech recognition models on `L40S` and `H200` GPUs, with five runs per case. The prediction was refuted. Speech recognition left the GPU idle on both cards, with busy shares of {{cell:gc:P-001#asr|l40s@s}} and {{cell:gc:P-001#asr|h200@s}}, yet no setting with several processes stayed within the limit. The estimated gain from several processes was below one in all six cases. The speech result depends on how strict the latency limit is. This is a demonstration study of a question others have already studied, and we claim no new finding.

## ps-2

A GPU is paid for by time, and one small model on its own often leaves much of it unused. An operator can batch requests in one process, which loads the weights once, or run several processes of the same model that share the card. One way to choose is to profile each model over batch sizes and process counts first, as ParvaGPU does {{cite:gc:S-019}}. A cheaper test would read the answer from one instance: if the GPU stays busy under its best batch size, keep batching; if it sits idle, add processes.

This paper tests that idea on its own data, for three small models on two GPUs. The prediction and its decision rule were written down and frozen before the data was collected. They were written after a pilot on `L40S`, which already suggested that speech recognition might go against the prediction. No setting with several processes had been run on `H200`.

## ps-3

ParvaGPU profiles each model over sizes of a GPU partition, batch sizes and numbers of MPS processes, and picks a combination from the profile {{cite:gc:S-019}}. In its example with one vision model, more processes added much throughput at little latency cost in a larger partition, and little throughput at much more latency once a partition was already highly utilized. EnerTune, by Sinha et al., models performance and power from a subset of configurations and uses the models to choose where each model runs and with what allocation, frequency and batch size, so as to save energy within latency targets {{cite:gc:S-020}}. Its authors note that running several instances of one model in small allocations draws more power, because each instance holds its own weights. For large language model serving, Recasens et al. choose a batch size and then add replicas in the memory it leaves free; they report higher throughput than one instance at the largest batch size, and attribute the gain mainly to filled gaps on the CPU side {{cite:gc:S-018}}. For Whisper on one card, the `asrpack` project found that one batched copy did more work on waiting requests than eight copies under MPS, and that GPU utilization was a poor guide to the work done. With requests arriving at random under a latency budget, both arrangements sustained the same highest rate. Each of its setups ran once {{cite:gc:S-017}}.

## ps-4

**Models.** Text generation used `Qwen3-1.7B` with {{literal: 512}} tokens in and {{literal: 128}} out, decoded greedily. Image generation used `Stable Diffusion v1.5` at `512x512` pixels with {{literal: 20}} steps. Speech recognition used `Whisper large-v3-turbo` on English clips of {{literal: 30}} seconds. The models ran with `transformers` and `diffusers`.

**Settings.** A setting is a number of processes times a batch size. The fourteen settings were one process at batch `1`, `2`, `4`, `8`, `16` and `32`; two processes at batch `1`, `2`, `4`, `8` and `16`; `4x1`, `4x2` and `8x1`. Processes shared the card under MPS. Every setting finished the same {{literal: 256}} samples, split equally between its processes, with all samples waiting at the start.

**Runs.** One run was one Slurm job on the Northeastern University Explorer cluster that held every setting of one model on one card, with sixteen CPU cores. The setting order was shuffled with the repeat number as seed. There were five runs for each model and card.

**Measures.** Throughput is {{literal: 256}} divided by the seconds of the slowest process, without model loading. Latency is the `p95` (nearest rank) of request or batch latencies, pooled over the five runs. A setting is within the limit when its latency is at most {{literal: 1.5}} times that of one process at batch `1` for the same model and card. The best single instance and the best setting with several processes are those with the highest mean throughput within the limit. The busy share `s` is the kernel and copy time of one profiled batch over the median batch latency of the best single instance, taken as the median over runs. `G` is the throughput of the best setting with several processes over that of the best single instance, as a geometric mean over runs with a {{literal: 95%}} `t` interval. It is zero when no setting with several processes is within the limit.

**Decision rule.** A case is one model on one card. It is idle when `s` is at most {{literal: 0.6}} and busy when `s` is at least {{literal: 0.9}}. An idle case holds when the whole interval of `G` is at or above {{literal: 1.2}}, and a busy case holds when the whole interval is at or below {{literal: 1.05}}. A predicted case whose whole interval is on the other side refutes the prediction. Support needs every predicted case to hold, with at least one of each kind.

**Analysis.** The analysis script was written after the rule was frozen and after a few single-run throughput figures had been seen while the jobs were watched. It was tested on made-up runs before it was applied to the collected values. The rule does not name a percentile method.

## ps-7

The idea was meant to save profiling: measure one instance, then decide. It failed on the side that matters for that purpose. A low busy share did not pick out cases where several processes pay off. Speech recognition had the lowest busy shares in the study, and its replicas missed the latency limit. We did not measure why. The host CPU, memory bandwidth and the way MPS interleaves kernels are untested candidates.

For these three models, tuning the batch size of one instance was the better first step: the estimate of `G` was below one in every case, at the frozen limit and at the looser limits tried afterwards. This is an observation on six cases and was not the subject of the rule. Others have reported gains from replicas, for small language models with gaps on the CPU side {{cite:gc:S-018}} and for a vision model in a larger GPU partition {{cite:gc:S-019}}, so the observation should not be carried to other models or serving software without measuring.

## ps-8

- **Backlog, no arrivals.** All samples waited at the start. Latency is the time to serve a request or batch and includes no queueing, so the results do not describe a service under a request stream.
- **Latency limit.** The limit is relative to one process at batch `1`. The speech recognition result, and with it the verdict, depends on the factor chosen.
- **Hardware.** Only `L40S` and `H200` were used. The `L40S` runs span two driver versions. One of the five `H200` speech runs used a different `H200` variant and host; a check made afterwards on the other four runs alone gives the same outcome. Multi-Instance GPU, time slicing and MPS thread limits were not tested.
- **Software.** Servers with continuous batching were not tested. The text model was limited by the host CPU.
- **Inputs.** Inputs repeat: one text prompt, four image prompts and eight audio clips.
- **Uncertainty.** The interval covers variation between runs only, not the choice of settings or the measured busy share. The `H200` text case sits next to the idle bound.
- **Prior sight of data.** The prediction was written after a pilot on `L40S` that already pointed to the speech result there. The `H200` cases had no pilot with several processes.

Two related questions of the same study were never run, and this paper says nothing about them: whether resident video memory limits how many models fit without affecting response latency (H-001), and whether replicas halve GPU-hours up to a load that a one-instance profile can bound (H-003).

## ps-9

An idle GPU did not mean that several processes would serve more. Speech recognition left both cards idle under one batched instance, and no setting with several processes met the latency limit, so the prediction was refuted. Whether several processes pay off has to be measured at the latency limit that will be used. For the three models here, batching in one instance was the place to start.
