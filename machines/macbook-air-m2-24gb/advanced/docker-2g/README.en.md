# 2 GiB Docker Desktop on the MacBook Air M2

[Français](README.md) · English

Docker Desktop was manually changed from 8 to 2 virtual CPUs, from 8 to 2 GiB of RAM, and from 1,024 to 512 MiB of guest swap. Docker reports 2,062,344,192 effective RAM bytes. The guest swap setting comes from the operator. Container restrictions and the macOS guard threshold match the earlier campaigns.

The operator measured 1.492 s before tuning, 0.248 s on the first post-tuning probe, then 0.263, 0.205, 0.217, 0.213 and 0.208 s across five repetitions. The mean is 0.2212 s and the median is 0.213 s. The observed reduction from the single baseline to the post-tuning mean is 85.2%. One baseline measurement cannot isolate the effect of the configuration change. After the repetitions, the operator reported a 90% macOS memory indicator, 2,542.31 MiB of used swap and no loaded model. [Operator measurements](results/manual-docker.json)

The automated probe uses the local `python:3.12-slim` image and runs `python -B -c pass` with the V3 restrictions, including the bind mount. The exact manual command was unavailable. The second series checks launch time at the scale of tenths of a second, and each series retains its own provenance.

Both Qwen variants repeat the instrumented V3 task. The `Docker run` total includes initial, intermediate and final validations within the task. `Docker rm` covers cleanup. Independent follow-up validation is outside the V3 duration. HTTP and Ollama durations overlap. The variants also differ in weights and quantization.

Qualification uses a 4,096-context arithmetic control, followed by the long corpus with a 32,768 context and a 512-token output cap if the guard permits it. A completed short probe establishes that the model loaded and responded under those conditions. The score records whether it gave the expected answer. GPU peaks cover the whole system and swap includes prior occupancy. The [previous campaign](../README.en.md) preserves the 8 GiB Docker and Docker-off trials.

To reproduce the series under the active configuration, run `caffeinate -i python3 scripts/docker_2g_macos.py`, then `python3 scripts/report_docker_2g_macos.py`. [Data and logs](results)

Within V3, the six MLX validations and cleanup totaled 1.87 s in both configurations. The five GGUF validations and cleanup took 1.50 s with the former configuration and 1.71 s with the new one. Both variants passed 30/30 under each configuration. The empty container probe and the V3 validation timings measure different operations.

With Docker at 2 GiB, LFM 24B completed at 4,096 and 32,768 after the first campaign's 4,096 run stopped. Its arithmetic answer was incorrect and its long response failed the schema. Gemma answered correctly at 4,096 and found all three anomalies at 32,768. It reached a 15% minimum on the long trial, and sampled system swap peaked at 4.72 GiB on the short trial. Inkling loaded and responded at 4,096 without giving the expected arithmetic answer. It reached the long-context guard after 6.09 s. Completed trials establish feasibility under the measured conditions. LFM and Gemma had little headroom on the long corpus.

<!-- measurements -->

Automated probe (s): 0.178, 0.130, 0.119, 0.173, 0.133. Mean 0.1465 s, median 0.1327 s.

| Runner | Docker | Status | Total s | Ollama s | Docker run s | Docker rm s | Docker total s | HTTP open s | HTTP read s | Req. | Out | V / H |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| mlx | 8 GiB | finished | 249.86 | 247.88 | 1.71 | 0.17 | 1.87 | 247.91 | 0.00 | 14 | 5021 | 20 / 10 |
| mlx | 2 GiB | finished | 266.40 | 264.44 | 1.70 | 0.17 | 1.87 | 264.47 | 0.00 | 14 | 5021 | 20 / 10 |
| gguf | 8 GiB | finished | 115.02 | 113.45 | 1.37 | 0.14 | 1.50 | 113.47 | 0.00 | 11 | 1928 | 20 / 10 |
| gguf | 2 GiB | finished | 109.50 | 107.73 | 1.55 | 0.16 | 1.71 | 107.75 | 0.00 | 11 | 1928 | 20 / 10 |

| Model | Test | Status | Runner | s | RAM min. % | Swap GiB | GPU GiB | Score |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| lfm2.5:24b | load-4k | finished | llamacpp | 14.21 | 17 | 1.97 | 14.39 | False |
| lfm2.5:24b | cache-long | finished | llamacpp | 85.04 | 16 | 1.97 | 15.27 | invalid JSON schema |
| gemma4:26b-a4b | load-4k | finished | mlx | 12.27 | 25 | 4.72 | 15.71 | True |
| gemma4:26b-a4b | cache-long | finished | mlx | 111.55 | 15 | 4.40 | 16.94 | 3/3 |
| inkling2-mini-iq4-nl:latest | load-4k | finished | llamacpp | 12.11 | 24 | 3.57 | 15.07 | False |
| inkling2-mini-iq4-nl:latest | cache-long | memory_pressure_guard | — | 6.09 | 8 | 3.75 | 17.04 | — |
