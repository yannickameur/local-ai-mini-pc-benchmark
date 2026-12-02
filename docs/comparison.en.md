# Machine comparison

[Français](comparison.md) | English

| Hardware or software | Jarvis | MacBook Air M2 |
| --- | --- | --- |
| Machine | BMAX B8A Pro G9C1 | MacBook Air (M2, 2022), Mac14,2 |
| CPU and architecture | Ryzen 7 8745HS, x86-64 | Apple M2, ARM64, eight cores |
| GPU | Integrated Radeon 780M | Integrated 10-core Apple M2 GPU |
| Memory | 32 GiB shared DDR5-4800 | 24 GiB unified |
| SSD | Unrecorded here | 1 TB |
| OS | Ubuntu 26.04 | macOS 27.2.1 (26B131), Darwin 27.2.0 |
| Ollama | 0.40.19, Vulkan | 0.40.19, MLX on Metal GPU observed for Qwen |
| Test execution | Docker on Linux for V2/V3 | Docker Desktop, ARM64 Linux VM |
| Cooling | Uncharacterized in the archive | Passive |
| Documented purchase price | Unavailable | Unavailable |

[Jarvis machine page](../machines/jarvis-bmax-b8a-pro/README.en.md) · [Mac machine page](../machines/macbook-air-m2-24gb/README.en.md)

## Measurements by benchmark

| Benchmark | Jarvis | MacBook Air M2 |
| --- | --- | --- |
| LRU | Eight published rates from 3.43 to 58.61 tokens/s | See attempts and individual throughput. The initial Qwen run was interrupted after 226 s. |
| Long context | Qwen finds 3/3 anomalies, 454.22 prompt tokens/s and 19.24 generated tokens/s in 50.54 s | Qwen finds 3/3 anomalies across all three runs. With the model unloaded on the initial server, Ollama reports 223.69 prompt tokens/s and 18.65 generated tokens/s in 89.90 s. |
| BugFix | Earlier independent nine-test suite scores | New eight-test suite reported separately. |
| Tool Calling | Tool selection and arguments for five requests | Same task. Structured calls are evaluated without execution. |
| Agentic V1 | Five tests on the host | Same project and tests, validated in Docker. |
| Agentic V2 | Qwen and Gemma, 20 visible tests each | See individual results and model status. |
| Agentic V3 | Qwen 30/30 in 63.45 s, Gemma 30/30 in 99.29 s | See durations, visible and hidden validation and stop reason in the CSV. |

[Mac results by model and benchmark](../machines/macbook-air-m2-24gb/results/runs.csv) · [Combination status](../machines/macbook-air-m2-24gb/results/campaign-state.json) · [Jarvis data](../results/data)

Both initial Qwen long-context traces record 18,066 input tokens. The Mac warm repetitions reused 18,062 and 18,065 tokens from the prompt cache. Throughput differences describe the complete configurations. The Jarvis digest is unavailable, the weight format and runner differ, and prompt reuse affects the Mac warm results. The measurements cannot isolate the effect of hardware architecture.

V1 durations include different validation mechanisms. RAM, free memory, swap and pressure measurements have OS-specific definitions and units. The Mac data stores requested context and ingested token counts separately. A skipped or missing run leaves compatibility unverified.

## Tuning

The [Jarvis series](../results/data/gemma-context.csv) shows Gemma throughput between 4,096 and 32,768 allocated context. Historical logs describe KV cache memory. The Mac configuration and run tracker show which settings were actually tested. Vulkan and TTM settings apply to Jarvis. [Mac configuration](../machines/macbook-air-m2-24gb/configuration.json)

GPT-5.6 Luna Low remains the historical remote reference for Agentic V3. Any medians and rankings apply to the individual benchmark. These small Python projects do not measure general model performance.

<!-- machine-results:start -->
### LRU

| Model | Jarvis | Mac | Mac profile | Mac digest | Mac status |
| --- | --- | --- | --- | --- | --- |
| qwen3.5:4b | 22.32 t/s | — | — | — | execution failed |
| gemma4:26b-a4b | 31.07 t/s | — | — | — | not run (conservative_weight_cap) |
| lfm2.5:24b | 39.81 t/s | — | — | — | not run (memory_pressure_guard_observed_at_qualification) |
| lfm2.5:8b | 58.61 t/s | 39.25 t/s · — | single-model | 9cf756159fc2 | measured |
| lfm3:1.7b | 57.52 t/s | 43.10 t/s · 4/4, 4/5, 5/5 | single-model | f609fc0ab12a | measured |
| devstral-small-2:24b | 4.89 t/s | — | — | — | not run (memory_pressure_guard_observed_at_qualification) |
| muse-glimmer:30b | 4.32 t/s | — | — | — | not run (conservative_weight_cap) |
| hf.co/axteam/Nanbeige4.3-33B-GGUF:Q4_K_M | 3.43 t/s | — | — | — | not run (conservative_weight_cap) |


### long-context

| Model | Jarvis | Mac | Mac profile | Mac digest | Mac status |
| --- | --- | --- | --- | --- | --- |
| qwen3.5:4b | 3/3 | 18.49 t/s · 256.76 in t/s · 3/3 | existing, single-model | 7f3251fa6878 | measured |
| gemma4:26b-a4b | 3/3 | — | — | — | not run (conservative_weight_cap) |
| lfm2.5:24b | 3/3 | — | — | — | not run (memory_pressure_guard_observed_at_qualification) |
| lfm2.5:8b | 0/3 | 41.26 t/s · 560.96 in t/s · — | single-model | 9cf756159fc2 | execution failed |
| lfm3:1.7b | 3/3 | 34.72 t/s · 557.28 in t/s · — | single-model | f609fc0ab12a | measured |
| devstral-small-2:24b | — | — | — | — | not run (memory_pressure_guard_observed_at_qualification) |
| muse-glimmer:30b | — | — | — | — | not run (conservative_weight_cap) |
| hf.co/axteam/Nanbeige4.3-33B-GGUF:Q4_K_M | — | — | — | — | not run (conservative_weight_cap) |


### BugFix

| Model | Jarvis | Mac | Mac profile | Mac digest | Mac status |
| --- | --- | --- | --- | --- | --- |
| qwen3.5:4b | 4/9 | 5/8 · 12.61 s | existing, single-model | 7f3251fa6878 | measured |
| gemma4:26b-a4b | 9/9 | — | — | — | not run (conservative_weight_cap) |
| lfm2.5:24b | no final code | — | — | — | not run (memory_pressure_guard_observed_at_qualification) |
| lfm2.5:8b | — | — · 36.39 s | single-model | 9cf756159fc2 | measured |
| lfm3:1.7b | — | — · 54.17 s | single-model | f609fc0ab12a | measured |
| devstral-small-2:24b | — | — | — | — | not run (memory_pressure_guard_observed_at_qualification) |
| muse-glimmer:30b | — | — | — | — | not run (conservative_weight_cap) |
| hf.co/axteam/Nanbeige4.3-33B-GGUF:Q4_K_M | — | — | — | — | not run (conservative_weight_cap) |


### Tool Calling

| Model | Jarvis | Mac | Mac profile | Mac digest | Mac status |
| --- | --- | --- | --- | --- | --- |
| qwen3.5:4b | 5/5 | 5/5 · 10.59 s | existing, single-model | 7f3251fa6878 | measured |
| gemma4:26b-a4b | 5/5 | — | — | — | not run (conservative_weight_cap) |
| lfm2.5:24b | 5/5 | — | — | — | not run (memory_pressure_guard_observed_at_qualification) |
| lfm2.5:8b | — | 5/5 · 15.60 s | single-model | 9cf756159fc2 | measured |
| lfm3:1.7b | — | 5/5 · 4.10 s | single-model | f609fc0ab12a | measured |
| devstral-small-2:24b | — | — | — | — | not run (memory_pressure_guard_observed_at_qualification) |
| muse-glimmer:30b | — | — | — | — | not run (conservative_weight_cap) |
| hf.co/axteam/Nanbeige4.3-33B-GGUF:Q4_K_M | — | — | — | — | not run (conservative_weight_cap) |


### Agentic V1

| Model | Jarvis | Mac | Mac profile | Mac digest | Mac status |
| --- | --- | --- | --- | --- | --- |
| qwen3.5:4b | 5/5 | 5/5 · 48.27 s | existing, single-model | 7f3251fa6878 | measured |
| gemma4:26b-a4b | 5/5 | — | — | — | not run (conservative_weight_cap) |
| lfm2.5:24b | 0/5 | — | — | — | not run (memory_pressure_guard_observed_at_qualification) |
| lfm2.5:8b | — | 0/5 · 6.61 s | single-model | 9cf756159fc2 | measured |
| lfm3:1.7b | — | 5/5 · 58.09 s | single-model | f609fc0ab12a | measured |
| devstral-small-2:24b | — | — | — | — | not run (memory_pressure_guard_observed_at_qualification) |
| muse-glimmer:30b | — | — | — | — | not run (conservative_weight_cap) |
| hf.co/axteam/Nanbeige4.3-33B-GGUF:Q4_K_M | — | — | — | — | not run (conservative_weight_cap) |


### Agentic V2

| Model | Jarvis | Mac | Mac profile | Mac digest | Mac status |
| --- | --- | --- | --- | --- | --- |
| qwen3.5:4b | 20/20 | 20/20 · 265.01 s | single-model | 7f3251fa6878 | measured |
| gemma4:26b-a4b | 20/20 | — | — | — | not run (conservative_weight_cap) |
| lfm2.5:24b | — | — | — | — | not run (memory_pressure_guard_observed_at_qualification) |
| lfm2.5:8b | — | 7/20 · 12.99 s | single-model | 9cf756159fc2 | measured |
| lfm3:1.7b | — | 7/20 · 70.79 s | single-model | f609fc0ab12a | measured |
| devstral-small-2:24b | — | — | — | — | not run (memory_pressure_guard_observed_at_qualification) |
| muse-glimmer:30b | — | — | — | — | not run (conservative_weight_cap) |
| hf.co/axteam/Nanbeige4.3-33B-GGUF:Q4_K_M | — | — | — | — | not run (conservative_weight_cap) |


### Agentic V3

| Model | Jarvis | Mac | Mac profile | Mac digest | Mac status |
| --- | --- | --- | --- | --- | --- |
| qwen3.5:4b | 30/30 | 20/20 + 10/10 · 315.05 s | single-model | 7f3251fa6878 | measured |
| gemma4:26b-a4b | 30/30 | — | — | — | not run (conservative_weight_cap) |
| lfm2.5:24b | — | — | — | — | not run (memory_pressure_guard_observed_at_qualification) |
| lfm2.5:8b | — | 7/20 + 5/10 · 16.04 s | single-model | 9cf756159fc2 | measured |
| lfm3:1.7b | — | 7/20 + 5/10 · 71.45 s | single-model | f609fc0ab12a | measured |
| devstral-small-2:24b | — | — | — | — | not run (memory_pressure_guard_observed_at_qualification) |
| muse-glimmer:30b | — | — | — | — | not run (conservative_weight_cap) |
| hf.co/axteam/Nanbeige4.3-33B-GGUF:Q4_K_M | — | — | — | — | not run (conservative_weight_cap) |
<!-- machine-results:end -->

[Complementary MacBook Air M2 campaign](../machines/macbook-air-m2-24gb/advanced/README.en.md)

[2 GiB Docker Desktop follow-up](../machines/macbook-air-m2-24gb/advanced/docker-2g/README.en.md)

[Final MacBook Air M2 qualification and recommendations](../machines/macbook-air-m2-24gb/advanced/final/README.en.md)
