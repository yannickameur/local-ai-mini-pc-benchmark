# Machine comparison — Local AI

[Français](comparison.md) | English

The challenge remains local AI on a sub-€400 mini-PC (declared budget; purchase price not documented). BMAX is our reference machine; other platforms provide comparison points for its capabilities, performance and limitations. On Agentic V3, optimized BMAX takes approximately 23% less time than the optimized MacBook Air M2, with the same Qwen GGUF artifact and the same 30/30 score. These results are not a general hardware ranking. This overview focuses on the final qualified configurations.

BMAX is the reference for the sub-€400 challenge without a dedicated GPU. Other machines show what more expensive hardware delivers on documented workloads. Purchase prices are optional. Compare only documented configurations and keep timing boundaries visible.

## The two machines

| BMAX | MacBook Air M2 (2022) |
| :---: | :---: |
| ![BMAX mini-PC illustration](images/bmax-b8a-pro.svg) | ![MacBook Air illustration](images/macbook-air-m2.svg) |
| Ryzen 7 8745HS · Radeon 780M | Apple M2 · 10-core GPU |
| 32 GiB shared DDR5-4800 | 24 GiB unified memory |
| Ubuntu 26.04 · Vulkan | macOS 27.2.1 · Metal |
| Ollama 0.40.19 · Linux Docker | Ollama 0.40.19 · 2 GiB Docker Desktop |
| [Machine page](../machines/bmax-b8a-pro/README.en.md) | [Machine page](../machines/macbook-air-m2-24gb/README.en.md) |

*Original schematic illustrations, not photographs.*

### BMAX — strengths and limitations

- **Strengths:** declared budget below €400 (purchase price undocumented); 32 GiB RAM, approximately 24.5 GiB accessible to Ollama/Vulkan after TTM tuning; Qwen qualified on the three selected Agentic V3 repetitions.
- **Limitations:** shared memory without dedicated GPU; historical Gemma V3 reached 26.35 GiB peak Linux system RAM and both new 4K cache profiles hit the swap guard; the heavy dense models tested are slow. Long-term stability of the TTM setting has not been demonstrated.

### MacBook Air M2 — strengths and limitations

- **Strengths:** portable, silent passive cooling, Metal acceleration; Qwen GGUF qualified at 32K with Q4 cache; Gemma passes short 2K tasks under monitoring.
- **Limitations:** 24 GiB unified memory, recommended Metal working set of 17.76 GiB; large models approach the memory guard; Gemma V3 interrupted and Inkling not qualified for long context. No thermal conclusion beyond the short measured window.

![Qualified Agentic V3 configurations](../charts/agentic-v3-final.svg)

## Selected models by machine

| Use | BMAX | MacBook Air M2 |
| --- | --- | --- |
| Agentic development | **Qwen 3.5 4B GGUF, Q8:** 30/30 on all three runs, median 66.76 s; main KV buffer 544 MiB. | **Qwen 3.5 4B GGUF:** 30/30 on three Q4 repetitions, median 86.75 s. |
| Targeted bug fixing | **Gemma 4 26B:** Historical BugFix 9/9 and V3 30/30 in 99.29 s. The new Q8 and Q4 load probes stopped at 4K. | **Gemma 4 26B:** BugFix 8/8 at 2K only, monitored. V3 not qualified. |
| Tool selection | Qwen, Gemma and LFM 24B and LFM 3 1.7B: 5/5 each. LFM 3 is the smallest of the tested candidates. | Qwen GGUF, LFM 3 1.7B and LFM 2.5 8B: 5/5 each on measured cases. Gemma: 5/5 at 2K, monitored. |
| Long-context analysis | Qwen, Gemma, LFM 24B and LFM 3 1.7B: 3/3 anomalies found. | Qwen GGUF: 3/3; Gemma: 3/3 near the memory threshold, without 32K agentic qualification. |

Dedicated REVIEW, QA, ANALYST, ARCHITECT and UX/UI profiles still need specific tests. These selections are neither a universal ranking nor a deployed AIDO configuration.

## Final configuration

| Setting | BMAX | MacBook Air M2 |
| --- | --- | --- |
| Runner / acceleration | Vulkan | llama.cpp / Metal for Qwen GGUF |
| V3 reference context | 32,768 | 32,768 |
| Flash Attention | Enabled | Enabled |
| KV cache | Q8 for Qwen GGUF V3 | Q4 for Qwen GGUF V3 |
| Parallelism / resident models | 1 / 1 | 1 / 1 |
| Docker | Native Linux | 2 vCPU, 2 GiB, 512 MiB swap |

Mac Q4 cache yielded 30/30 on each V3 repetition with a 288 MiB main KV buffer. This setting does not automatically transfer to MLX.

![Qwen KV cache comparison across both machines](../charts/qwen-kv-comparison.en.svg)

Same GGUF artifact, 18/18 successful runs (30/30 each). Q8 is selected on BMAX; Q4 on Mac. 

## Nine local models at a glance

| Model | Observed strengths | Observed weaknesses | Verdict |
| --- | --- | --- | --- |
| Qwen 3.5 4B | Compact; V3 30/30 on both machines; long context 3/3; tools 5/5. | Partial BugFix (BMAX 4/9, Mac 5/8; different suites). No final Mac LRU code in comparative trials. | Selected on both; GGUF on Mac. |
| Gemma 4 26B-A4B | BugFix 9/9 and V3 30/30 on BMAX; BugFix 8/8 and tools 5/5 at 2K on Mac. | BMAX Q8 and Q4 interrupted at 4K; Mac V3 interrupted. | Historical BMAX result retained; monitored short tasks on Mac. |
| LFM 2.5 24B | BMAX long context 3/3, tools 5/5. | Verbose reasoning; no final BugFix code, V1 0/5; Two new BMAX load interruptions; Mac long output outside schema and low memory margin. | Experimental analysis/tool candidate. |
| LFM 2.5 8B | Fast BMAX generation; Mac tools 5/5. | BMAX long context 0/3 and two new load interruptions; Mac V3 12/30. | Explore tool selection; not selected for agentic DEV. |
| LFM 3 1.7B | Very compact; BMAX long context 3/3; tools 5/5 and V1 5/5 on both machines. | V3 12/30 on both; BMAX hit the generation limit. | Selected for the tested lightweight tool scenarios. |
| Devstral Small 2 24B | Produced LRU code on BMAX. | BMAX LRU 4.89 t/s; Mac memory guard. | Not selected on these configurations. |
| Muse Glimmer 30B | Produced LRU code on BMAX. | BMAX LRU 4.32 t/s; Mac not qualified, loading not attempted. | Not selected; general quality untested. |
| Nanbeige 4.3 33B Q4 | Inference possible on tuned BMAX. | BMAX LRU 3.43 t/s; large weights; not attempted on Mac. | Not selected; general quality untested. |
| Inkling 2 Mini IQ4_NL | Loads at 4K on Mac; tools 4/5 with Docker stopped. | Invalid LRU/BugFix code; memory guard at 32K; agentic work unqualified. | BMAX imported the same artifact; two 4K loads stopped at the swap guard before generation. |

Negative and unexecuted cases remain distinct. Tool, analysis and bug-fix observations come from available campaigns; not all were repeated under the final profile.

## Interpreting the results

**Agentic V3** uses six files, eight bugs, twenty visible tests and ten hidden tests. Both machines ran the same Qwen GGUF artifact in the final series. BMAX Q8: 66.76 s median (65.74–73.57 s). Mac Q4: 86.75 s median (71.63–87.12 s). Each range covers three 30/30 runs. Runner, GPU backend and cache differ. The historical 63.45 s BMAX result has no recorded model digest.

Historical cloud reference GPT-5.6 Luna Low obtains 30/30 in 33.56 s, excluding independent final Docker validation. It is not a third local machine.

The historical BMAX BugFix suite uses nine cases. The new BMAX runs use the common eight-case suite from Mac. macOS and Linux memory indicators are not directly equivalent. Conclusions apply to these tasks, not general model quality.

## Data and reproducibility

[Community reports](https://yannickameur.github.io/local-ai-mini-pc-benchmark/) · [Contribute your benchmarks](../CONTRIBUTING.md)

[BMAX final campaign](../machines/bmax-b8a-pro/final/README.en.md) · [Historical BMAX results](../results/data) · [Final Mac qualification](../machines/macbook-air-m2-24gb/advanced/final/README.en.md) · [Multi-machine protocol](machine-protocol.en.md)

