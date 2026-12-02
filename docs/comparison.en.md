# Machine comparison — Local AI

[Français](comparison.md) | English

Two machines, nine local models studied, one goal: choose models that suit each configuration and task. This overview focuses on the final qualified configurations rather than the tuning timeline.

## The two machines

| Jarvis — BMAX B8A Pro | MacBook Air M2 (2022) |
| :---: | :---: |
| ![BMAX mini-PC illustration](images/bmax-b8a-pro.svg) | ![MacBook Air illustration](images/macbook-air-m2.svg) |
| Ryzen 7 8745HS · Radeon 780M | Apple M2 · 10-core GPU |
| 32 GiB shared DDR5-4800 | 24 GiB unified memory |
| Ubuntu 26.04 · Vulkan | macOS 27.2.1 · Metal |
| Ollama 0.40.19 · Linux Docker | Ollama 0.40.19 · 2 GiB Docker Desktop |
| [Machine page](../machines/jarvis-bmax-b8a-pro/README.en.md) | [Machine page](../machines/macbook-air-m2-24gb/README.en.md) |

*Original schematic illustrations, not photographs.*

### Jarvis — strengths and limitations

- **Strengths:** declared budget below €400 (purchase price undocumented); 32 GiB RAM, approximately 24.5 GiB accessible to Ollama/Vulkan after TTM tuning; Qwen and Gemma qualified on Agentic V3.
- **Limitations:** shared memory without dedicated GPU; Gemma reaches 26.35 GiB peak system RAM on V3 with memory pressure; the heavy dense models tested are slow. Long-term stability of the TTM setting has not been demonstrated.

### MacBook Air M2 — strengths and limitations

- **Strengths:** portable, silent passive cooling, Metal acceleration; Qwen GGUF qualified at 32K with Q4 cache; Gemma passes short 2K tasks under monitoring.
- **Limitations:** 24 GiB unified memory, recommended Metal working set of 17.76 GiB; large models approach the memory guard; Gemma V3 interrupted and Inkling not qualified for long context. No thermal conclusion beyond the short measured window.

## Selected models by machine

| Use | Jarvis | MacBook Air M2 |
| --- | --- | --- |
| Agentic development | **Qwen 3.5 4B:** 30/30, 63.45 s; low system footprint (9.75 GiB peak). | **Qwen 3.5 4B GGUF:** 30/30 on three Q4 repetitions, median 86.75 s. |
| Targeted bug fixing | **Gemma 4 26B:** BugFix 9/9; V3 30/30 in 99.29 s. Memory monitoring required. | **Gemma 4 26B:** BugFix 8/8 at 2K only, monitored. V3 not qualified. |
| Tool selection | Qwen, Gemma and LFM 24B: 5/5 each. Qwen preferred for its low footprint. | Qwen GGUF, LFM 3 1.7B and LFM 2.5 8B: 5/5 each on measured cases. Gemma: 5/5 at 2K, monitored. |
| Long-context analysis | Qwen, Gemma, LFM 24B and LFM 3 1.7B: 3/3 anomalies found. | Qwen GGUF: 3/3; Gemma: 3/3 near the memory threshold, without 32K agentic qualification. |

Dedicated REVIEW, QA, ANALYST, ARCHITECT and UX/UI profiles still need specific tests. These selections are neither a universal ranking nor a deployed AIDO configuration.

## Final configuration

| Setting | Jarvis | MacBook Air M2 |
| --- | --- | --- |
| Runner / acceleration | Vulkan | llama.cpp / Metal for Qwen GGUF |
| V3 reference context | 32,768 | 32,768 |
| Flash Attention | Enabled | Enabled |
| KV cache | Q8 | Q4 for Qwen GGUF V3 |
| Parallelism / resident models | 1 / 1 | 1 / 1 |
| Docker | Native Linux | 2 vCPU, 2 GiB, 512 MiB swap |

Mac Q4 cache yielded 30/30 on each V3 repetition with a 288 MiB main KV buffer. This setting does not automatically transfer to MLX.

## Nine local models at a glance

| Model | Observed strengths | Observed weaknesses | Verdict |
| --- | --- | --- | --- |
| Qwen 3.5 4B | Compact; V3 30/30 on both machines; long context 3/3; tools 5/5. | Partial BugFix (Jarvis 4/9, Mac 5/8; different suites). No final Mac LRU code in comparative trials. | Selected on both; GGUF on Mac. |
| Gemma 4 26B-A4B | BugFix 9/9 and V3 30/30 on Jarvis; BugFix 8/8 and tools 5/5 at 2K on Mac. | High memory pressure; Mac V3 interrupted. | Selected on Jarvis; monitored short tasks on Mac. |
| LFM 2.5 24B | Jarvis long context 3/3, tools 5/5. | Verbose reasoning; no final BugFix code, V1 0/5; Mac long output outside schema and low memory margin. | Experimental analysis/tool candidate. |
| LFM 2.5 8B | Fast Jarvis generation; Mac tools 5/5. | Jarvis long context 0/3; Mac V3 12/30. | Explore tool selection; not selected for agentic DEV. |
| LFM 3 1.7B | Very compact; Jarvis long context 3/3; Mac tools 5/5 and V1 5/5. | Sometimes lengthy reasoning; Mac V3 12/30. | Lightweight candidate for simple tasks and tools. |
| Devstral Small 2 24B | Produced LRU code on Jarvis. | Jarvis LRU 4.89 t/s; Mac memory guard. | Not selected on these configurations. |
| Muse Glimmer 30B | Produced LRU code on Jarvis. | Jarvis LRU 4.32 t/s; Mac not qualified, loading not attempted. | Not selected; general quality untested. |
| Nanbeige 4.3 33B Q4 | Inference possible on tuned Jarvis. | Jarvis LRU 3.43 t/s; large weights; not attempted on Mac. | Not selected; general quality untested. |
| Inkling 2 Mini IQ4_NL | Loads at 4K on Mac; tools 4/5 with Docker stopped. | Invalid LRU/BugFix code; memory guard at 32K; agentic work unqualified. | Experimental; no Jarvis benchmark. |

Negative and unexecuted cases remain distinct. Tool, analysis and bug-fix observations come from available campaigns; not all were repeated under the final profile.

## Interpreting the results

**Agentic V3:** six files, eight bugs, twenty visible and ten hidden tests. Qwen obtains 30/30 on both machines: Jarvis 63.45 s (one trial), Mac 86.75 s (median of three Q4 trials). The historical Jarvis weight digest is unknown, runners and timing boundaries differ: this is not a controlled hardware-only experiment.

Historical cloud reference GPT-5.6 Luna Low obtains 30/30 in 33.56 s, excluding independent final Docker validation. It is not a third local machine.

Jarvis (nine cases) and Mac (eight cases) BugFix suites differ. macOS and Linux memory indicators are not directly equivalent. Conclusions apply to these tasks, not general model quality.

## Data and reproducibility

[Jarvis results](../results/data) · [Final Mac qualification](../machines/macbook-air-m2-24gb/advanced/final/README.en.md) · [Multi-machine protocol](machine-protocol.md)

Initial and intermediate trials remain archived: [first Mac campaign](../machines/macbook-air-m2-24gb/README.en.md), [complementary tuning](../machines/macbook-air-m2-24gb/advanced/README.en.md), [2 GiB Docker](../machines/macbook-air-m2-24gb/advanced/docker-2g/README.en.md). They are not presented as recommended configurations.
