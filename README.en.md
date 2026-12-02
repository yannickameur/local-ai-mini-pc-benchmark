# Local AI Mini-PC Benchmark

[Français](README.md) | English

Experimental campaign, November 29–December 1, 2026. Goal: identify local AI models suitable for software development and other AI roles on a mini-PC costing less than €400 (declared budget; purchase price is not documented here).

**This repository is an initial reproducibility archive, not a universal LLM ranking.** Not every model completed every benchmark. Negative results are retained.

## Machines

| BMAX B8A Pro | MacBook Air M2 (2022) |
| :---: | :---: |
| <a href="machines/bmax-b8a-pro/README.en.md"><img src="docs/images/bmax-b8a-pro.svg" width="160" alt="BMAX B8A Pro"></a> | <a href="machines/macbook-air-m2-24gb/README.en.md"><img src="docs/images/macbook-air-m2.svg" width="160" alt="MacBook Air M2"></a> |
| Ryzen 7 8745HS · Radeon 780M · 32 GiB | Apple M2 · GPU 10 cores · 24 GiB |
| Ubuntu · Vulkan | macOS · Metal |
| [Machine details](machines/bmax-b8a-pro/README.en.md) | [Machine details](machines/macbook-air-m2-24gb/README.en.md) |

[Illustrated machine comparison and model selection](docs/comparison.en.md) · [Contribute a new machine](CONTRIBUTING.md)

<!-- macos-summary:start -->
**Final machine comparison:** Qwen 3.5 4B passes Agentic V3 with 30/30 on both machines (BMAX 63.45 s, Mac GGUF Q4 median 86.75 s). Gemma is selected on BMAX and limited to monitored short tasks on Mac. See the [illustrated comparison and nine-model summary](docs/comparison.en.md).
<!-- macos-summary:end -->

## Models tested

| Model | Provider | Official reference |
| --- | --- | --- |
| <a href="https://huggingface.co/Qwen/Qwen3.5-4B"><img src="https://cdn-avatars.huggingface.co/v1/production/uploads/6215ca5692c0ecfba9186921/hrRM50-6XcdWgg2AKpENG.jpeg" width="32" height="32" alt="Qwen"> Qwen 3.5 4B</a> | Qwen | [Model page](https://huggingface.co/Qwen/Qwen3.5-4B) |
| <a href="https://huggingface.co/google/gemma-4-26B-A4B-it"><img src="https://cdn-avatars.huggingface.co/v1/production/uploads/5dd96eb166059660ed1ee413/WtA3YYitedOr9n02eHfJe.png" width="32" height="32" alt="Google"> Gemma 4 26B-A4B</a> | Google | [Model page](https://huggingface.co/google/gemma-4-26B-A4B-it) |
| <a href="https://www.liquid.ai/models"><img src="https://cdn-avatars.huggingface.co/v1/production/uploads/61b8e2ba285851687028d395/EsTgVtnM2IqVRKgPdfqcB.png" width="32" height="32" alt="Liquid AI"> LFM 2.5 24B</a> | Liquid AI | [Model page](https://www.liquid.ai/models) |
| <a href="https://huggingface.co/LiquidAI/LFM2.5-8B-A1B"><img src="https://cdn-avatars.huggingface.co/v1/production/uploads/61b8e2ba285851687028d395/EsTgVtnM2IqVRKgPdfqcB.png" width="32" height="32" alt="Liquid AI"> LFM 2.5 8B</a> | Liquid AI | [Model page](https://huggingface.co/LiquidAI/LFM2.5-8B-A1B) |
| <a href="https://huggingface.co/LiquidAI/LFM3-1.7B"><img src="https://cdn-avatars.huggingface.co/v1/production/uploads/61b8e2ba285851687028d395/EsTgVtnM2IqVRKgPdfqcB.png" width="32" height="32" alt="Liquid AI"> LFM 3 1.7B</a> | Liquid AI | [Model page](https://huggingface.co/LiquidAI/LFM3-1.7B) |
| <a href="https://huggingface.co/mistralai/Devstral-Small-2-24B-Instruct-2512"><img src="https://cdn-avatars.huggingface.co/v1/production/uploads/634c17653d11eaedd88b314d/9OgyfKstSZtbmsmuG8MbU.png" width="32" height="32" alt="Mistral AI"> Devstral Small 2 24B</a> | Mistral AI | [Model page](https://huggingface.co/mistralai/Devstral-Small-2-24B-Instruct-2512) |
| <a href="https://huggingface.co/meta-models/Muse-Glimmer-30B"><img src="https://cdn-avatars.huggingface.co/v1/production/uploads/64c115d1f661ace7c4022432/EbzfQisFJBEcKWDWLyV5O.png" width="32" height="32" alt="Meta"> Muse Glimmer 30B</a> | Meta | [Model page](https://huggingface.co/meta-models/Muse-Glimmer-30B) |
| <a href="https://huggingface.co/Nanbeige/Nanbeige4.3-33B"><img src="https://cdn-avatars.huggingface.co/v1/production/uploads/646f0d118ff94af23bc44aab/GXHCollpMRgvYqUXQ2BQ7.png" width="32" height="32" alt="Nanbeige LLM Lab"> Nanbeige 4.3 33B Q4</a> | Nanbeige LLM Lab | [Model page](https://huggingface.co/Nanbeige/Nanbeige4.3-33B) |
| <a href="https://huggingface.co/thinkingmachines/Inkling-2-Mini"><img src="https://cdn-avatars.huggingface.co/v1/production/uploads/680a76de1b8d08640089fab0/r60-JyW_pv4llgjEyDYj9.png" width="32" height="32" alt="Thinking Machines Lab"> Inkling 2 Mini IQ4_NL</a> | Thinking Machines Lab | [Model page](https://huggingface.co/thinkingmachines/Inkling-2-Mini) |

Inkling 2 Mini was tested on Mac only; it has not yet been tested on BMAX. Logos are publisher avatars from their official Hugging Face model pages (not individual model logos). Links identify upstream models, not necessarily the exact quantized benchmark artifacts.

Cloud reference (separate): [GPT-5.6 Luna Low via Codex](https://openai.com/codex/).

## Hardware and tuning

BMAX B8A Pro G9C1, Ryzen 7 8745HS, integrated Radeon 780M, 32 GB DDR5-4800, Ubuntu 26.04, Ollama 0.40.19, Vulkan. No dedicated graphics card. BIOS V1.4_272 after update. Memory accessible to Vulkan/Ollama increased from approximately 15.6 to 24.5 GiB after adjusting the TTM limit. This is shared system memory, not additional physical VRAM.

See the [configuration and protocol](docs/protocol.en.md).

## Results

![Raw generation speed](charts/generation-lru.png)

Historical throughput figures come from the LRU test (some complete output traces are still missing). They do not measure code quality, and generated reasoning tokens count toward throughput.

| Model | Approx. disk size | Long context (3 bugs) | BugFix | Tool calling | Agentic V1 | Agentic V2 | Agentic V3 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Qwen 3.5 4B | 3.3 GB | 3/3 | 4/9 | 5/5 | 5/5 | 20/20 | 30/30 |
| Gemma 4 26B-A4B | 18 GB | 3/3 | 9/9 | 5/5 | 5/5 | 20/20 | 30/30 |
| LFM 2.5 24B | 14 GB | 3/3 | No final code | 5/5 | 0/5 | — | — |
| LFM 2.5 8B | 5.2 GB | 0/3 | — | — | — | — | — |
| LFM 3 1.7B | 1.1 GB | 3/3 | — | — | — | — | — |
| Devstral Small 2 24B | 15 GB | — | — | — | — | — | — |
| Muse Glimmer 30B | 18 GB | — | — | — | — | — | — |
| Nanbeige 4.3 33B Q4 | 20 GB | — | — | — | — | — | — |
| GPT-5.6 Luna Low (Codex, cloud) | — | — | — | — | — | — | 30/30 |

— = not evaluated. The nine-test BugFix suites were reconstructed separately using equivalent criteria, but are not strictly identical. Long-context scores are annotations of the results, not scores produced by an automated testing script. V2 and V3 use the same project; V3 adds ten tests not supplied to the agent.

![Agentic V3 durations](charts/agentic-v3-duration.png)

| Model | Visible tests | Hidden tests | Duration | Peak system RAM | Min. available RAM |
|---|---:|---:|---:|---:|---:|
| Qwen 3.5 4B | 20/20 | 10/10 | 63.45 s | 9.75 GiB | 20.38 GiB |
| Gemma 4 26B | 20/20 | 10/10 | 99.29 s | 26.35 GiB | 3.78 GiB |
| Luna 5.6 Low | 20/20 | 10/10 | 33.56 s | 4.79 GiB | 25.35 GiB |

Local run durations include initial and final Docker validation; Codex duration measures its execution, excluding independent final validation. Luna inference runs remotely. All three models produced the same fixes on this small project; this does not establish general equivalence.

![RAM during runs](charts/agentic-v3-memory.png)

Time series start when monitoring starts, not exactly when the request starts. These figures measure total system RAM, not isolated LLM consumption. Logs were sampled approximately once per second.

![Gemma context and speed](charts/gemma-context.png)

The same short prompt was used with allocated contexts from 4K to 32K. At 4K, Gemma's two main KV buffers use 380 MiB in FP16 and 201.88 MiB in Q8 (−46.9%). This is not a reduction in total RAM usage and excludes other buffers.

## Reproduce V2 and V3 locally

Requirements: Python 3, Ollama with the local model installed, Docker and the `python:3.12-slim` image. Use an isolated test machine without secrets or production data. The scripts execute generated code in Docker with networking disabled and resource limits; this is not an absolute security guarantee.

```bash
docker pull python:3.12-slim
ollama list
export OLLAMA_BENCH_URL=http://127.0.0.1:11434
export BENCH_OUTPUT_DIR="$PWD/new-results"
mkdir -p "$BENCH_OUTPUT_DIR"
python3 scripts/agentic_v3.py qwen3.5:4b
ollama stop qwen3.5:4b
python3 scripts/agentic_v3.py gemma4:26b-a4b
```

In a second terminal, run `bash scripts/monitor.sh | tee new-results/memory.log`, then stop monitoring with Ctrl+C. Use a separate log file per run. The Python scripts embed the initial projects, prompts, tools and tests. The paid API branch of V3 is disabled in this edition; the endpoint and output directory are configurable. The adapted scripts were syntax-checked but not rerun with Ollama in the archive preparation environment.

## Repository contents and provenance

- `scripts/`: adapted V2/V3 benchmark scripts and monitoring script.
- `scripts/historical/`: imported historical [BugFix](scripts/historical/run.py), [tool calling](scripts/historical/toolcalling.py) and [Agentic V1](scripts/historical/agentic.py) scripts, with machine-specific values sanitized.
- `prompts/`: original long-context corpus, transcribed LRU/BugFix prompts and [original BugFix prompt](prompts/bugfix-original.txt).
- `results/logs/`: available benchmark traces, with selected paths, hostnames and session IDs anonymized; ANSI codes removed from text logs.
- `results/data/`: summary CSVs and time series. V3 metrics were recalculated from original logs and JSON/JSONL files. LRU throughput and context series include transcribed historical measurements.
- `charts/`: four PNG charts. Chart labels and original logs may remain in French.

Still to complete, if available: missing full LRU output logs, independent BugFix tests, exact Codex commands, model and Docker image fingerprints, purchase dates/prices. Do not publish personal configuration files, keys, unrelated logs or secrets.

## Future work

Qualify DEV, REVIEW, QA, ANALYST, ARCHITECT and UX/UI profiles separately. Do not permanently discard models that underperform in agentic development: they may have different strengths. No changes to AIDO's existing cloud agent configuration are proposed here.

## Limitations

Two machines, few repetitions and predominantly Python tasks. Prompts, generation budgets, tokenizers, caches and orchestrators differ across experiments. Loading time depends in part on the system cache. Scores do not predict quality on a complex project or UX/UI performance. The TTM increase led to episodes of memory pressure; long-term stability has not been demonstrated.

## License

[MIT](LICENSE) for the project's original scripts and documentation. Experimental results are shared for reproducibility to the extent of the rights held by contributors. This license does not extend to third-party model weights, software, trademarks or their own licenses.

## Historical source archive

The three historical scripts and the original BugFix prompt have already been imported from BMAX. The optional helper `python3 scripts/import_bmax_sources.py ~/aido-benchmarks` is retained to document the import process and sanitize machine-specific paths and addresses. It is not required to obtain the published sources.

The historical Agentic V1 script executes generated code on the host: keep it for traceability, **do not run it outside an isolated environment**. The historical scripts have not been validated after adaptation and may still require their original directory layout. Use the adapted V2/V3 scripts in `scripts/` for the documented local reproduction procedure.
