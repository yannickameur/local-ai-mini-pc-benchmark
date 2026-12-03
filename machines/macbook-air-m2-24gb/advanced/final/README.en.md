# Final MacBook Air M2 qualification

[Français](README.md) · English

Docker Desktop is fixed at 2 vCPUs and 2 GiB. The [initial snapshot](results/initial.json) records boot time, memory pressure, swap and Docker memory. The launcher leaves machine boot, macOS memory settings and the previous safety restrictions under their existing controls.

Qwen GGUF runs three alternating FP16, Q8 and Q4 trials with Flash Attention requested. Each trial starts with the model unloaded and reuses the 32,768-context V3 prompts, settings and tests. The comparison requires llama.cpp confirmation of the effective K and V types and Flash mode. Timings include Docker validation within the task. Independent validation follows each trial.

Gemma starts with BugFix, Tool Calling and V3 at 4,096. The 8,192 and 16,384 stages are load probes. The historical-context suite at 32,768 follows if no guard triggered. After the 4,096 stop and recovery of memory headroom, a separate 2,048 profile was attempted with no upward escalation. Reduced-context trials keep prompts and tests and change the context window. BugFix uses the Mac reference test suite. Requested or reported context capacity alone does not establish how much input was ingested.

Run `caffeinate -i python3 scripts/final_macos.py`, then `python3 scripts/report_final_macos.py`. Files from the [prior campaigns](../README.en.md) are preserved. [Data](results) · [Charts](charts) · [Multi-machine protocol](../../../../docs/machine-protocol.en.md)

## Recommended configurations

| Model | Workloads and settings on this Mac |
| --- | --- |
| Qwen 3.5 4B GGUF | Agentic V3 at 32,768 with Flash Attention and Q4 KV. All three trials passed 30/30, with an 86.75 s median and a 288 MiB main KV buffer. Retain FP16 as the reference control. Earlier Tool Calling scored 5/5 and BugFix scored 5/8. |
| Qwen 3.5 4B MLX | Alternative for Tool Calling or runner comparison. V3 passes, with a longer resolution path in earlier trials. The GGUF cache knobs do not transfer to MLX. |
| Gemma 4 26B | Monitored BugFix at 2,048 (8/8) and Tool Calling at 2,048 (5/5). BugFix reached the guard at 4,096 and V3 at 2,048. The historical 32,768 protocol remains unqualified for these three tasks. |
| LFM 3 1.7B and LFM 2.5 8B | Tool selection for the measured cases (5/5). The V3 runs scored 12/30. |
| LFM 2.5 24B | Monitored experiments with 2 GiB Docker. The 32,768 corpus finished near the guard and failed the response schema. |
| Inkling 2 Mini IQ4_NL | Monitored short trials at 4,096. Tool Calling scored 4/5 with Docker stopped. Long context at 32,768 and V3 with Docker active remain unqualified. |
| Devstral 24B, Muse Glimmer 30B and Nanbeige 33B | No production configuration qualified in these campaigns on this Mac. |

The Q4 choice applies to the measured Qwen GGUF V3 task. Three repetitions per profile cannot establish general quality equivalence. Prior comparative Qwen LRU trials produced no final code, and initial LRU trials on the other models had mixed results. The new trials focus on V3 and Gemma.

<!-- measurements -->

| Cache | Trials | Verified cache | Qualified | KV Mio | Median s | Min s | Max s |
| --- | --- | --- | --- | --- | --- | --- | --- |
| f16 | 3 | 3 | 3 | 1024.00 | 112.10 | 99.46 | 117.10 |
| q8_0 | 3 | 3 | 3 | 544.00 | 117.19 | 103.50 | 121.50 |
| q4_0 | 3 | 3 | 3 | 288.00 | 86.75 | 71.63 | 87.12 |

| Contexte | Test | Status | Wall s | Memory min. % | Score |
| --- | --- | --- | --- | --- | --- |
| 2048 | Agentic V3 | memory_pressure_guard | 24.40 | 12 | — |
| 2048 | BugFix | finished | 24.44 | 15 | 8/8 |
| 2048 | Tool Calling | finished | 14.29 | 16 | 5/5 |
| 4096 | BugFix | memory_pressure_guard | 24.51 | 13 | — |
| 4096 | Tool Calling | not_run_after_guard | — | — | — |
| 4096 | Agentic V3 | not_run_after_guard | — | — | — |
| 8192 | Load probe | not_run_after_guard | — | — | — |
| 16384 | Load probe | not_run_after_guard | — | — | — |
| 32768 | BugFix | not_run_after_guard | — | — | — |
| 32768 | Tool Calling | not_run_after_guard | — | — | — |
| 32768 | Agentic V3 | not_run_after_guard | — | — | — |

[Individual Qwen runs and KV allocations](charts/qwen-v3-cache.svg)
