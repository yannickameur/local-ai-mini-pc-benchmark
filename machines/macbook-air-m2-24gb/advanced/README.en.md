# MacBook Air M2 · Complementary campaign

[Français](README.md) · English

This campaign preserves the [first campaign](../README.en.md). Tables are regenerated from the original traces and [new trials](results). Ollama times are shown in seconds after conversion from the API nanosecond counters.

## Why Agentic V3 takes five minutes on the Mac

The median Mac trial took 315.05 s, of which Ollama reported 312.92 s. Jarvis took 63.45 s, of which Ollama reported 62.02 s. Decode accounts for 218.80 s of the 251.59 s total difference. Task-specific throughput is 18.53 tokens/s on the median Mac run and 22.21 on Jarvis. The Mac mainly produced 4.33 times as many tokens. The three Mac trials had the same 14 requests, 24 executed tool calls and 5,021 output tokens. Jarvis used 10 requests, 15 tool calls and 1,160 output tokens. Both passed 30/30 through different resolution paths.

Prefill accounts for about 31.88 s of the difference. The Mac reused 45,073 of 53,902 tokens (83.6%) and Jarvis reused 18,401 of 21,718 (84.7%). That leaves 8,829 and 3,317 uncached input tokens respectively. Aggregate load times were similar. Time outside the Ollama total was 2.13 s on the median Mac run and 1.43 s on Jarvis. This covers containers, HTTP time outside the server metric and harness overhead. Historical traces lack separate Docker timing. The new harness times Docker execution, cleanup and HTTP without transmitting timing data to the agent.

In the median Mac run, turns 9–11 (a rewrite, a test invocation and another rewrite) account for 3,858 tokens and about 212 s of decode. All three replies also contain free text despite `think=false`. Jarvis reached validation with one test invocation and without that sequence of revisions.

The new instrumented MLX run scored 30/30 in 249.86 s, with the same 5,021 output tokens and 24 tool calls. The six Docker runs took 1.71 s in total, and cleanup took 0.17 s. HTTP timers sum to 247.91 s. The decode rate of 23.07 tokens/s is close to Jarvis on this task. [MLX timings](results/qwen-mlx/Agentic%20V3/timings.json)

## Variants, memory and protocol

- Qwen `qwen3.5:4b` is the first campaign's NVFP4 MLX variant. The GGUF candidate `qwen3.5:4b-q4_K_M` comes from the Ollama registry. Jarvis lists a similar weight size, with no manifest available. Differences may come from the runner, quantization or template. [Ollama GGUF variant](https://ollama.com/library/qwen3.5:4b-q4_K_M)
- Both variants use the same prompts, settings and criteria. Runs start with the model unloaded, with context set to 4,096 for LRU and 32,768 for other tasks. The original V3 suite runs in Docker. Independent validation remains outside the reported V3 duration.
- The cache profiles change one setting at a time between Flash off and on, then between FP16, Q8 and Q4 with Flash requested. The 500-function corpus measures quality and prefill. The gardening list is a decode control capped at 512 tokens. Effective cache format requires runner log evidence. macOS GPU memory is a system-wide measurement.
- Gemma was retested at 4,096 with Docker stopped and the memory guards enabled. This short control does not qualify V3 with Docker active or long context.
- Inkling 2 Mini is added with the prithivMLmods `Inkling-2-Mini.IQ4_NL.gguf` candidate. The Hugging Face registry reports 14,922,755,744 bytes and SHA-256 `018a6ba25efa424f69b5b1b0d7bb3204430aff14ccacc8783986c42937e3d39a`. It is the smallest IQ4_NL file identified among the repositories examined. Ollama support for the official model and this GGUF artifact are separate questions. [GGUF file](https://huggingface.co/prithivMLmods/Inkling-2-Mini-GGUF/blob/main/Inkling-2-Mini.IQ4_NL.gguf) · [Ollama release notes](https://github.com/ollama/ollama/releases)

On LRU, MLX reached 240 s without final code. GGUF stopped after 173.06 s at 23.85 tokens/s, but its final response field was empty. The measured output includes reasoning tokens and the functional result also failed.

In the instrumented comparison, GGUF passed 30/30 in 115.02 s versus 249.86 s for MLX, a 54% reduction across these two trials. It produced 1,928 tokens across 11 requests and 16 calls versus 5,021 tokens, 14 requests and 24 calls on MLX. Its decode was slightly slower (21.27 versus 23.07 tokens/s). Docker and cleanup took 1.50 s on GGUF. Both variants found the three long-context anomalies, with Markdown-fenced JSON. Both scored 5/8 on BugFix and 5/5 on Tool Calling. Ollama reports 4.2 billion parameters for the GGUF artifact and 4.5 billion for the MLX bundle, using each artifact's metadata. The duration difference describes the observed artifact–runner pair and resolution path. [Metadata](results/model-metadata.json) · [GGUF timings](results/qwen-gguf/Agentic%20V3/timings.json)

## Implementation and memory checks

In Ollama 0.40.19 the GGUF path forwards the Flash Attention option and K/V cache types to `llama-server`. The MLX path creates its client without these options and allocates cache arrays from the K and V tensor data types. The MLX profiles are therefore negative controls for Ollama settings and cannot measure an effective cache precision switch. Effective GGUF settings are checked in runner logs. [GGUF launch path](https://github.com/ollama/ollama/blob/v0.40.19/llm/llama_server.go) · [Runner selection](https://github.com/ollama/ollama/blob/v0.40.19/server/sched.go#L631) · [MLX cache](https://github.com/ollama/ollama/blob/v0.40.19/mlxrunner/cache/kvcache.go#L70)

Idle Docker accounts for 1,505.58 MiB of summed RSS across the sampled processes. Those processes were absent when Docker was stopped. The VM reports 8,319,705,088 bytes of configured RAM. The available-memory indicator moved from 87% to 86% in the paired snapshots. Summed RSS can count shared pages. The indicator difference includes filesystem cache changes.

Gemma answered the short control correctly, with 16,152,662,376 GPU-resident bytes reported by Ollama. The minimum sampled available-memory indicator was 17%. Peak swap was about 2.47 GiB, and the Inkling download was running during this trial. This confirms that the short load is feasible under these conditions, with limited stability headroom. [Gemma trace](results/gemma-4k-docker-off/load-4k/run.json)

Inkling IQ4_NL imported as architecture `inkling2_loop` in the llama.cpp runner. At 4,096 context with Docker stopped, Ollama reported 15,164,631,940 GPU-resident bytes. The response reached the 32-token control limit without producing the expected integer. The load and inference probe qualified it for the matrix. [Inkling trace](results/inkling-4k-docker-off/load-4k/run.json)

At 32,768 context in llama.cpp on Metal, logs confirm 1,024 MiB in FP16, 544 MiB in Q8 (−46.9%) and 288 MiB in Q4 (−71.9%) for the main KV buffer. All four GGUF profiles ingested 18,066 tokens and found the three anomalies, with Markdown fences around the JSON. Enabling Flash in FP16 reduced the system-wide sampled GPU peak from 11.66 to 5.58 GiB on the long corpus, with the same KV buffer size. Q8 and Q4 measured 5.39 and 4.95 GiB respectively. The cache savings did not yield consistent speed gains here. Each profile was run once, with a narrow quality check. [Profile logs](results)

With Docker active, the Inkling LRU run stopped after 38.46 s. The sampled minimum was 14%. With Docker stopped and the same 4,096 context, it finished in 157.81 s at 15.24 tokens/s, with a sampled minimum of 19%. The raw response had 216 lines and invalid Python syntax. The 32,768 long-context trial reached the guard after 6.09 s even with Docker stopped. Agentic trials require Docker during inference. They were skipped after the guard triggered on the 4,096 LRU trial. [Matrix and stop reasons](results/summary.json)

In the additional 4,096-context profile with Docker stopped, Inkling scored 4/5 on Tool Calling in 32.46 s. BugFix finished in 147.96 s, but the 43-line output failed syntax analysis. These controls use a lower context than the standard matrix. Code validation runs after Docker restarts, using the same criteria.

## Reproduction

With both Qwen variants installed, Docker Desktop running, the local `python:3.12-slim` image and Ollama idle on port 11434, run `python3 scripts/advanced_macos.py --comparative --cache`. The `--heavy` profile requires Docker stopped and the IQ4_NL variant imported under `inkling2-mini-iq4-nl:latest`. The `--inkling-suite` flag uses the previous load probe. Run `--inkling-docker-off` and `--inkling-short-4k` separately while Docker is stopped, then run `--score-deferred` after restart. Regenerate tables and charts with `scripts/report_advanced_macos.py` and `scripts/chart_advanced_macos.py`. [Charts](charts)

[2 GiB Docker Desktop follow-up](docker-2g/README.en.md)

[Final MacBook Air M2 qualification](final/README.en.md)

<!-- auto -->

| Machine | Total s | Ollama s | Load s | Prefill s | Decode s | In | Cached | Uncached | Out | Req. | Tools | Outside s |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Jarvis | 63.45 | 62.02 | 1.92 | 7.80 | 52.23 | 21718 | 18401 | 3317 | 1160 | 10 | 15 | 1.43 |
| Mac | 263.73 | 261.87 | 1.14 | 33.02 | 227.36 | 53902 | 45073 | 8829 | 5021 | 14 | 24 | 1.86 |
| Mac | 321.70 | 319.56 | 1.45 | 41.29 | 276.39 | 53902 | 45073 | 8829 | 5021 | 14 | 24 | 2.14 |
| Mac | 315.05 | 312.92 | 1.84 | 39.68 | 271.03 | 53902 | 45073 | 8829 | 5021 | 14 | 24 | 2.13 |

| Docker | Free indicator % | Docker RSS MiB | Guest RAM bytes | Swap |
| --- | --- | --- | --- | --- |
| docker-off | 82 | 0.00 | — | total = 1024.00M  used = 149.69M  free = 874.31M |
| docker-off-paired | 87 | 0.00 | — | total = 4096.00M  used = 2436.56M  free = 1659.44M |
| docker-on | 86 | 1505.58 | 8319705088 | total = 4096.00M  used = 2396.56M  free = 1699.44M |

| Profile | Runner Flash | K type | Main KV buffer MiB |
| --- | --- | --- | --- |
| cache-gguf-f16 | enabled | f16 | 1024 |
| cache-gguf-off | disabled | f16 | 1024 |
| cache-gguf-q4 | enabled | q4_0 | 288 |
| cache-gguf-q8 | enabled | q8_0 | 544 |
| cache-mlx-f16 | — | — | — |
| cache-mlx-off | — | — | — |
| cache-mlx-q4 | — | — | — |
| cache-mlx-q8 | — | — | — |

| Profile | Test | Status | Wall s | Decode t/s | In | Out | Score | GPU memory max (bytes) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| cache-gguf-f16 | cache-decode | finished | 30.49 | 18.21 | 37 | 512 | — | 5566414848 |
| cache-gguf-f16 | cache-long | finished | 103.33 | 16.69 | 18066 | 132 | 3/3 | 5993185280 |
| cache-gguf-off | cache-decode | finished | 30.46 | 18.66 | 37 | 512 | — | 12433309696 |
| cache-gguf-off | cache-long | finished | 107.30 | 12.56 | 18066 | 132 | 3/3 | 12517261312 |
| cache-gguf-q4 | cache-decode | finished | 32.48 | 17.03 | 37 | 512 | — | 5286330368 |
| cache-gguf-q4 | cache-long | finished | 111.68 | 13.13 | 18066 | 132 | 3/3 | 5312184320 |
| cache-gguf-q8 | cache-decode | finished | 32.47 | 17.49 | 37 | 512 | — | 5699928064 |
| cache-gguf-q8 | cache-long | finished | 123.75 | 10.95 | 18066 | 132 | 3/3 | 5792350208 |
| cache-mlx-f16 | cache-decode | finished | 24.37 | 22.52 | 37 | 512 | — | 5046845440 |
| cache-mlx-f16 | cache-long | finished | 75.04 | 20.14 | 18066 | 126 | 3/3 | 6806749184 |
| cache-mlx-off | cache-decode | finished | 24.38 | 22.44 | 37 | 512 | — | 5246353408 |
| cache-mlx-off | cache-long | finished | 73.01 | 19.89 | 18066 | 126 | 3/3 | 6946144256 |
| cache-mlx-q4 | cache-decode | finished | 24.38 | 22.18 | 37 | 512 | — | 5278547968 |
| cache-mlx-q4 | cache-long | finished | 77.17 | 20.11 | 18066 | 126 | 3/3 | 7104200704 |
| cache-mlx-q8 | cache-decode | finished | 26.42 | 20.44 | 37 | 512 | — | 5339054080 |
| cache-mlx-q8 | cache-long | finished | 75.06 | 19.98 | 18066 | 126 | 3/3 | 7001309184 |
| gemma-4k-docker-off | load-4k | finished | 19.66 | 6.06 | 28 | 3 | — | 17061380096 |
| inkling-4k-docker-off | load-4k | finished | 10.09 | 16.70 | 28 | 32 | — | 16269459456 |
| inkling-docker-off | LRU | finished | 157.81 | 15.24 | 67 | 2328 | — | 16327835648 |
| inkling-docker-off | long-context | memory_pressure_guard | 6.09 | — | — | — | — | 14567505920 |
| inkling-qualified | LRU | memory_pressure_guard | 38.46 | — | — | — | — | 16662003712 |
| inkling-short-4k | BugFix | finished | 147.96 | 14.69 | 377 | 2048 | — | 16213245952 |
| inkling-short-4k | Tool Calling | finished | 32.46 | — | — | — | 4/5 | 16218062848 |
| qwen-gguf | Agentic V3 | finished | 115.02 | 21.27 | 26971 | 1928 | 20/20 + 10/10 | 5855379456 |
| qwen-gguf | BugFix | finished | 14.22 | 20.12 | 311 | 200 | 5/8 | 5531254784 |
| qwen-gguf | LRU | finished | 173.06 | 23.85 | 59 | 4037 | — | 4224352256 |
| qwen-gguf | Tool Calling | finished | 18.29 | — | — | — | 5/5 | 5739675648 |
| qwen-gguf | long-context | finished | 95.58 | 18.48 | 18066 | 132 | 3/3 | 6100664320 |
| qwen-mlx | Agentic V3 | finished | 249.86 | 23.07 | 53902 | 5021 | 20/20 + 10/10 | 6491684864 |
| qwen-mlx | BugFix | finished | 12.20 | 24.00 | 311 | 192 | 5/8 | 5135810560 |
| qwen-mlx | LRU | deadline | 240.09 | — | — | — | — | 5311954944 |
| qwen-mlx | Tool Calling | finished | 10.17 | — | — | — | 5/5 | 5869174784 |
| qwen-mlx | long-context | finished | 71.25 | 20.27 | 18066 | 131 | 3/3 | 7309557760 |
