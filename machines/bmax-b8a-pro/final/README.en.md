# BMAX final campaign

[Français](README.md) · English

[Anonymized inventory](inventory.json) · [Run plan](plan.json) · [Results and statuses](summary.json) · [Per-run evidence](runs)

This campaign adds Linux/Vulkan measurements to the historical results. The full manifest digest of `qwen3.5:4b` is `d8b0f5e9760cd1682034f292d7ef72ec46f432149be0df7574bf2d6e92e38c04`. It matches `qwen3.5:4b-q4_K_M` from the final Mac campaign. The earlier 63.45 s BMAX run did not record its weight digest. [Mac run metadata](../../macbook-air-m2-24gb/advanced/final/results/final-qwen-q4_0-r1/model.json)

<!-- results:start -->
## New measurements

### Qwen GGUF — Agentic V3, 32K

| Cache | Confirmed passes | Time or median (s) | Range (s) | KV (MiB) | Peak Linux RAM (GiB) |
| --- | ---: | ---: | ---: | ---: | ---: |
| FP16 | 3/3 | 66.68 | 66.32 – 69.05 | 1024 | 12.22 |
| Q8 | 3/3 | 66.76 | 65.74 – 73.57 | 544 | 11.66 |
| Q4 | 3/3 | 93.91 | 90.93 – 94.02 | 288 | 11.35 |

![Qwen Vulkan cache chart](qwen-kv.svg)

**Selected profile: Q8.** Selection requires three independently verified 30/30 runs and confirmed Flash Attention, K and V. Among profiles within 5% of the fastest median, the smaller KV allocation wins.

### Gemma and Inkling memory stages

| Model | Cache | Context | Outcome | Min. available (GiB) | Peak PSI full (%) | Swap-out (MiB) |
| --- | --- | ---: | --- | ---: | ---: | ---: |
| Gemma 4 26B-A4B | Q8 | 4096 | Guard interruption | 18.88 | 2.17 | 519.32 |
| Inkling 2 Mini IQ4_NL | Q8 | 4096 | Guard interruption | 24.43 | 4.67 | 195.03 |
| Inkling 2 Mini IQ4_NL | Q8 | 4096 | Guard interruption | 25.44 | 1.91 | 434.89 |
| Inkling 2 Mini IQ4_NL | Q8 | 8192 | Not run | — | — | — |
| Inkling 2 Mini IQ4_NL | Q8 | 16384 | Not run | — | — | — |
| Inkling 2 Mini IQ4_NL | Q8 | 32768 | Not run | — | — | — |
| Gemma 4 26B-A4B | Q4 | 4096 | Guard interruption | 26.08 | 0.12 | 284.48 |
| Gemma 4 26B-A4B | Q4 | 8192 | Not run | — | — | — |
| Gemma 4 26B-A4B | Q4 | 16384 | Not run | — | — | — |
| Gemma 4 26B-A4B | Q4 | 32768 | Not run | — | — | — |
| Gemma 4 26B-A4B | Q8 | 8192 | Not run | — | — | — |
| Gemma 4 26B-A4B | Q8 | 16384 | Not run | — | — | — |
| Gemma 4 26B-A4B | Q8 | 32768 | Not run | — | — | — |

### Task results and reasoning

| Model | Task | Outcome | Generated tokens | Responses with reasoning | Generation-limit stops |
| --- | --- | --- | ---: | ---: | ---: |
| LFM 2.5 24B | [BugFix (8)](runs/lfm24-bugfix/run.json) | Guard interruption | — | — | — |
| LFM 2.5 8B | [BugFix (8)](runs/lfm8-bugfix/run.json) | Guard interruption | — | — | — |
| LFM 3 1.7B | [BugFix (8)](runs/lfm17-bugfix/run.json) | Guard interruption | — | — | — |
| LFM 3 1.7B | [BugFix (8)](runs/lfm17-bugfix-retry/run.json) | Functional failure · 7/8 | 341 | 0 | 0 |
| LFM 3 1.7B | [Tool Calling](runs/lfm17-tool-calling/run.json) | Passed · 5/5 | 85 | 0 | 0 |
| LFM 3 1.7B | [Agentic V1](runs/lfm17-agentic-v1/run.json) | Passed · 5/5 | 1818 | 0 | 0 |
| LFM 3 1.7B | [Agentic V2](runs/lfm17-agentic-v2/run.json) | Generation limit · 7/20 | 2286 | 0 | 1 |
| LFM 3 1.7B | [Agentic V3](runs/lfm17-agentic-v3/run.json) | Generation limit · 7/20 + 5/10 | 2286 | 0 | 1 |
| LFM 2.5 8B | [BugFix (8)](runs/lfm8-bugfix-retry/run.json) | Guard interruption | — | — | — |
| LFM 2.5 8B | Tool Calling | Not run | — | — | — |
| LFM 2.5 8B | Agentic V1 | Not run | — | — | — |
| LFM 2.5 8B | Agentic V2 | Not run | — | — | — |
| LFM 2.5 8B | Agentic V3 | Not run | — | — | — |
| LFM 2.5 24B | [BugFix (8)](runs/lfm24-bugfix-retry/run.json) | Guard interruption | — | — | — |
| LFM 2.5 24B | Agentic V2 | Not run | — | — | — |
| LFM 2.5 24B | Agentic V3 | Not run | — | — | — |
| Inkling 2 Mini IQ4_NL | LRU | Not run | — | — | — |
| Inkling 2 Mini IQ4_NL | BugFix (8) | Not run | — | — | — |
| Inkling 2 Mini IQ4_NL | long-context | Not run | — | — | — |
| Inkling 2 Mini IQ4_NL | Tool Calling | Not run | — | — | — |
| Inkling 2 Mini IQ4_NL | Agentic V1 | Not run | — | — | — |
| Inkling 2 Mini IQ4_NL | Agentic V2 | Not run | — | — | — |
| Inkling 2 Mini IQ4_NL | Agentic V3 | Not run | — | — | — |
| Gemma 4 26B-A4B | Agentic V3 Q4 r1 | Not run | — | — | — |
| Gemma 4 26B-A4B | Agentic V3 Q4 r2 | Not run | — | — | — |
| Gemma 4 26B-A4B | Agentic V3 Q4 r3 | Not run | — | — | — |
| Gemma 4 26B-A4B | BugFix (8) | Not run | — | — | — |
| Gemma 4 26B-A4B | Agentic V3 Q8 r1 | Not run | — | — | — |
| Gemma 4 26B-A4B | Agentic V3 Q8 r2 | Not run | — | — | — |
| Gemma 4 26B-A4B | Agentic V3 Q8 r3 | Not run | — | — | — |

V3 scores list visible and hidden tests separately. LRU uses the reference tests in addition to the model’s own tests. The historical benchmark and the new artifact-matched Qwen runs have separate timing series.
<!-- results:end -->

Raw Qwen generation throughput ranged from 21.18 to 21.87 t/s across the nine runs. Q4 generated 1,621 tokens and made 11 requests per run, versus 1,160 tokens and 10 requests with Q8. Local downloads overlapped with part of the first block. The following blocks resumed after a session interruption.

LFM 3 1.7B handled the five tool cases in 4.01 s wall time, at 59.82 generated t/s and 85 generated tokens, with no separate reasoning output. It passed V1 and reached the generation budget on V2 and V3. Gemma Q8/Q4 and Inkling never established a 4K load under the swap guard. The two larger Liquid models stopped during loading on both attempts. The recovery separated model groups by at least 15 seconds of swap stability (at most 1 MiB swapped out) and memory PSI full avg10 below 0.5%.

## Historical results and coverage

| Model | Historical LRU throughput | Long Context | Historical BugFix | Tools | V1 | V2 | V3 |
| --- | ---: | --- | --- | --- | --- | --- | --- |
| Qwen 3.5 4B | 22.32 t/s | 3/3 | 4/9 | 5/5 | 5/5 | 20/20 | 30/30 |
| Gemma 4 26B | 31.07 t/s | 3/3 | 9/9 | 5/5 | 5/5 | 20/20 | 30/30 |
| LFM 2.5 24B | 39.81 t/s | 3/3 | No final code | 5/5 | 0/5 | — | — |
| LFM 2.5 8B | 58.61 t/s | 0/3 | — | — | — | — | — |
| LFM 3 1.7B | 57.52 t/s | 3/3 | — | — | — | — | — |
| Devstral Small 2 24B | 4.89 t/s | — | — | — | — | — | — |
| Muse Glimmer 30B | 4.32 t/s | — | — | — | — | — | — |
| Nanbeige 4.3 33B Q4_K_M | 3.43 t/s | — | — | — | — | — | — |
| Inkling 2 Mini IQ4_NL | — | — | — | — | — | — | — |

“—” means no documented run. LRU throughput alone cannot establish code quality. The three P3 models were left out of the downloads. Their historical BMAX LRU runs were slow, and the campaign prioritized qualified models and candidates with more memory headroom. The historical BugFix suite has nine tests and the common suite has eight. Their scores are recorded separately. [Historical matrix](../../macbook-air-m2-24gb/historical-matrix.csv)

## Execution and guardrails

- Runs use a loopback Ollama instance and a dedicated store. The shared service, BIOS and hardware memory settings are outside the tuning procedure. Each run starts with an empty runner and retains the operating system's file cache.
- Docker validation disables networking and capabilities, mounts the project read-only, runs as an unprivileged user and sets 256 MiB, one CPU, 32 processes and a timeout. Independent V3 verification follows task completion. Hidden tests are injected after the agent has finished.
- Linux sampling records available memory, paging, PSI, shared GPU memory and available sensors every second. The run stops below 2 GiB available memory, above 128 MiB of swap-outs during the attempt, at 5% memory PSI `full avg10` or at 90 °C. The monitored suite also checks the kernel journal and, when configured, the shared Ollama service every five seconds.
- Memory stages use short generation and verify allocation of the specified context window. Long Context and Agentic V3 measure separate application workloads. Linux peaks use `MemTotal - MemAvailable`. macOS indicators use a different definition.
- A completed run can fail its tests. The summary distinguishes execution errors, timeouts, guard interruptions and unexecuted cases. The response data separates final text, reasoning and generation-limit stops.

## Reproduction

Prepare a dedicated Ollama store with the verified artifacts in the [inventory](inventory.json). The exact Mac Inkling artifact is the [IQ4_NL file](https://huggingface.co/prithivMLmods/Inkling-2-Mini-GGUF/blob/main/Inkling-2-Mini.IQ4_NL.gguf), 14,922,755,744 bytes, SHA-256 `018a6ba25efa424f69b5b1b0d7bb3204430aff14ccacc8783986c42937e3d39a`. The local import uses a Modelfile with `FROM` pointing to the verified GGUF.

Run from the repository root on a test machine with the inventory's Docker image and port 21434 available.

```bash
python3 scripts/campaign_bmax.py machines/bmax-b8a-pro/final/plan.json /tmp/bmax-runs /path/to/ollama-models
python3 scripts/report_bmax.py /tmp/bmax-runs
```

The runner writes an atomic `run.json` per attempt and skips completed stages on resume. Set `--shared-port` to monitor an existing loopback Ollama service as well. Review each stop reason before continuing independent attempts. The published evidence includes outputs, metrics, Docker verification and excerpts showing effective runner settings. Prior measurements remain in the archives. [Common protocol](../../../docs/machine-protocol.en.md)
