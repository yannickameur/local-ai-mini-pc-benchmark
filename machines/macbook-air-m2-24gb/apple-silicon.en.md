# Apple Silicon qualification

[Français](apple-silicon.md) | English

## Initial state

The Swift probe identified the Apple M2 Metal GPU and returned a recommended working set of 19,069,665,280 bytes (17.76 GiB), or 74% of the 24 GiB physical memory. The maximum size of one Metal buffer was 14,302,248,960 bytes. The allocation reported for the small Swift process applies to that process. The recommended working set is a sizing guide. Model loading is confirmed separately.

Read-only queries returned `0` for `iogpu.wired_limit_mb` and `iogpu.wired_lwm_mb`, with `iogpu.dynamic_lwm=1`. No kernel setting was changed. Docker Desktop reports 7.75 GiB in its Linux VM and eight virtual CPUs. The VM host process had about 1.18 GiB of resident memory during the check. Auxiliary process RSS values are stored separately. The macOS memory indicator read 62%, with no swap in use. [Initial snapshot](results/apple-silicon/initial.json) · [Metal API](https://developer.apple.com/documentation/metal/mtldevice/recommendedmaxworkingsetsize)

## Protocol

1. Existing Ollama server on loopback port 11434, Qwen 3.5 4B and the historical LRU prompt. Three attempts capped at 240 s. Streaming preserves partial outputs. Stream chunks do not always provide an exact token count.
2. Successive temporary servers on loopback port 11435, with cloud inference disabled and no other active model. The startup log records requested settings. The runner log provides evidence of their effect. The `17 × 23` task is a deterministic short control.
3. Three supplementary trials using the same LRU prompt with reasoning disabled. They describe a separate configuration from the baseline. Docker is used to evaluate the output.
4. Allocated contexts of 4,096, 8,192, 16,384 and 32,768 tokens. The original long corpus provides a check on allocated versus ingested tokens and detected anomalies.
5. Sequential model qualification, with 3 GiB below the Metal recommendation reserved when preflighting disk weight size. This is a conservative estimate before loading.
6. Six consecutive generations with Qwen using one fixed prompt. The monitor records accessible operating system indicators. Throughput also varies with cache, output length and output content. Throughput decline alone is insufficient to identify thermal throttling.

Flash Attention and KV changes require runner-level evidence. The Q4 test depends on effective support. `ollama ps` describes model residency, while the GPU activity and GPU system memory counters cover the whole machine. [Qualification plan](results/apple-silicon/phase-plan.json) · [Individual data](results/runs.csv) · [Charts](charts)


## Initial results

- All three baseline LRU trials reached the deadline without final code. The logs contain 4,138, 3,327 and 3,704 thinking events respectively and no answer events. Final throughput and token metrics were unavailable.
- With `think=false` and the single-request profile, the same prompt produced three outputs at 11.01 to 22.64 tokens/s. The first failed syntax analysis. The other two passed the four independent tests, while discovery found zero bundled tests. This supplementary control changes the reasoning mode.
- All nine configurations answered the short control correctly. Three output tokens per measurement make this a functional and configuration check with too little generation to rank throughput.
- The server reports 17.8 GiB on Metal. Qwen was fully GPU-resident. All four context settings reported 18,066 input tokens and found the three anomalies, including when `ollama ps` showed 4,096. On this runner the reported allocation is not a demonstrated input limit.
- The logs show effective parallelism of 1. They do not establish an effective change of attention algorithm or MLX cache type between FP16 and Q8. The Q4 check remained contingent on that evidence.
- The first thermal series includes system sleep intervals. Its rates and stream timestamps remain available. This series does not measure continuous load.

- The continuous series of six generations took about 132 s between the first and last stream events. Throughput stayed between 23.67 and 24.09 tokens/s. Sampled GPU activity reached 100% and the minimum memory indicator was 54%. Existing swap stayed at 24.38 MiB. The thermal state was nominal before and after. No throttling was observed during this interval. [Thermal readings](results/apple-silicon/sustained-thermal-awake.json)
- LFM 2.5 24B appeared 100% GPU-resident in llama.cpp at 4,096 context with a resident size of about 14 GB. The trial stopped when the memory indicator dropped to 13% and swap use reached 24.38 MiB. The observed load leaves inference stability unqualified. [LFM 24B attempt](results/data/0ec40214-50f9-40a5-8a1e-3087f6f76e1d/run.json)


## Reproduction

```bash
python3 scripts/inventory_apple_silicon.py
caffeinate -i python3 scripts/continue_apple_campaign.py --continuous-thermal
python3 scripts/summarize_macos.py
python3 scripts/chart_macos.py
```

The inventory requires Swift and Metal. The temporary server and its startup log are scoped to this campaign. Existing attempts are preserved and stages can resume after interruption. The launcher starts the full benchmark after qualification and selection of a verified profile.

<!-- qualification:start -->
## Individual measurements

| Test | Profile | No. | Status | Context | Input | Output | Output tokens/s | Memory indicator min. % |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| apple-baseline-lru | existing | 1 | timed_out | — | — | — | — | 62 |
| apple-baseline-lru | existing | 2 | timed_out | — | — | — | — | 61 |
| apple-baseline-lru | existing | 3 | timed_out | — | — | — | — | 63 |
| apple-lru-no-thinking | single-model | 1 | completed | 4096 | 61 | 578 | 11.01 | 64 |
| apple-lru-no-thinking | single-model | 2 | completed | 4096 | 61 | 485 | 22.64 | 63 |
| apple-lru-no-thinking | single-model | 3 | completed | 4096 | 61 | 286 | 22.17 | 63 |
| apple-context-long | context-16384 | 1 | completed | 16384 | 18066 | 126 | 19.45 | 55 |
| apple-context-long | context-32768 | 1 | completed | 32768 | 18066 | 126 | 10.85 | 57 |
| apple-context-long | context-4096 | 1 | completed | 4096 | 18066 | 126 | 18.44 | 55 |
| apple-context-long | context-8192 | 1 | completed | 8192 | 18066 | 126 | 6.02 | 56 |
| apple-profile-short | context-16384 | 1 | completed | 16384 | 27 | 3 | 15.26 | 83 |
| apple-profile-short | context-32768 | 1 | completed | 32768 | 27 | 3 | 15.19 | 83 |
| apple-profile-short | context-4096 | 1 | completed | 4096 | 27 | 3 | 14.56 | 83 |
| apple-profile-short | context-8192 | 1 | completed | 8192 | 27 | 3 | 15.50 | 83 |
| apple-profile-short | flash | 1 | completed | 4096 | 27 | 3 | 14.89 | 83 |
| apple-profile-short | fp16 | 1 | completed | 4096 | 27 | 3 | 14.77 | 83 |
| apple-profile-short | parallel-1 | 1 | completed | 4096 | 27 | 3 | 4.59 | 64 |
| apple-profile-short | q8 | 1 | completed | 4096 | 27 | 3 | 15.52 | 83 |
| apple-profile-short | single-model | 1 | completed | 4096 | 27 | 3 | 8.35 | 83 |
| apple-sustained | single-model-awake | 1 | completed | 4096 | 45 | 512 | 24.09 | 54 |
| apple-sustained | single-model-awake | 2 | completed | 4096 | 45 | 499 | 23.67 | 54 |
| apple-sustained | single-model-awake | 3 | completed | 4096 | 45 | 499 | 23.92 | 55 |
| apple-sustained | single-model-awake | 4 | completed | 4096 | 45 | 499 | 23.99 | 56 |
| apple-sustained | single-model-awake | 5 | completed | 4096 | 45 | 499 | 23.91 | 55 |
| apple-sustained | single-model-awake | 6 | completed | 4096 | 45 | 499 | 24.08 | 56 |

## Model loading

| Model | Status | Digest | Weights (GB) | Format | Quantization | Contexts |
| --- | --- | --- | --- | --- | --- | --- |
| lfm3:1.7b | qualified | f609fc0ab12a | 1.68 | safetensors | nvfp4 | 4096, 8192, 16384, 32768 |
| qwen3.5:4b | qualified | 7f3251fa6878 | 3.97 | safetensors | nvfp4 | 4096, 8192, 16384, 32768 |
| lfm2.5:8b | qualified | 9cf756159fc2 | 5.16 | gguf | Q4_K_M | 4096, 8192, 16384, 32768 |
| lfm2.5:24b | memory_pressure_guard_observed | 00a755688d0f | 14.53 | gguf | Q4_K_M | — |
| devstral-small-2:24b | memory_pressure_guard_observed | 24277f07f62d | 15.18 | gguf | Q4_K_M | — |
| gemma4:26b-a4b | deferred_for_metal_headroom | 48eb98ec778c | 16.15 | safetensors | — | — |
| muse-glimmer:30b | deferred_for_metal_headroom | de878ce33ad8 | 18.16 | gguf | Q4_K_M | — |
| hf.co/axteam/Nanbeige4.3-33B-GGUF:Q4_K_M | deferred_for_metal_headroom | 8fd89551b2f7 | 20.05 | gguf | Q4_K_M | — |

## Selected profile

The `single-model` profile limits the scheduler to one request and one resident model. The scheduler log and continuous series support that choice. Context is set per test. The Flash Attention and Q8 profiles remain separate trials with unverified effects on MLX. [JSON](results/apple-silicon/selected-profile.json)
<!-- qualification:end -->
