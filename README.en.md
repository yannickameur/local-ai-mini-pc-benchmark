# Local AI Mini-PC Benchmark

[Français](README.md) | English

## The challenge: local AI on a sub-€400 mini-PC

How far can a sub-€400 mini-PC go without a dedicated graphics card or paid APIs for local inference? The BMAX is the reference machine for this challenge (declared budget below €400; purchase price not documented).

The goal is to measure its practical capabilities in software development, analysis, bug fixing and tool calling, then compare them with other hardware platforms, including more expensive machines. Multi-machine contributions extend this challenge by showing what software optimization and model selection can achieve on a limited budget.

**First result:** on Agentic V3, using the same Qwen 3.5 4B GGUF artifact and each machine's optimized configuration, BMAX scores 30/30 in 66.76 s versus 86.75 s for the MacBook Air M2, approximately 23% less resolution time. Each median is based on three successful runs. This result applies to this benchmark, not to the machines' overall performance.

**This repository is an initial reproducibility archive, not a universal LLM ranking.** Not every model completed every benchmark. Negative results are retained.

> Community results are reported by their authors. Their format can be checked automatically. Project maintainers do not certify the reported performance.

## Machines

| BMAX | MacBook Air M2 (2022) |
| :---: | :---: |
| <a href="machines/bmax-b8a-pro/README.en.md"><img src="docs/images/bmax-b8a-pro.svg" width="160" alt="BMAX"></a> | <a href="machines/macbook-air-m2-24gb/README.en.md"><img src="docs/images/macbook-air-m2.svg" width="160" alt="MacBook Air M2"></a> |
| Ryzen 7 8745HS · Radeon 780M · 32 GiB | Apple M2 · GPU 10 cores · 24 GiB |
| Ubuntu · Vulkan | macOS · Metal |
| [Machine details](machines/bmax-b8a-pro/README.en.md) | [Machine details](machines/macbook-air-m2-24gb/README.en.md) |

[Illustrated machine comparison and model selection](docs/comparison.en.md) · [**Contribute your benchmarks**](CONTRIBUTING.md) · [Community reports](https://yannickameur.github.io/local-ai-mini-pc-benchmark/)

<!-- machine-summary:start -->
[Selected configurations and experimental evidence](docs/comparison.en.md)
<!-- machine-summary:end -->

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

Inkling’s verified IQ4_NL artifact was imported on BMAX. The swap guard stopped both 4K loads before generation. Logos are publisher avatars from their official Hugging Face model pages (not individual model logos). Links identify upstream models, not necessarily the exact quantized benchmark artifacts.

Cloud reference (separate): [GPT-5.6 Luna Low via Codex](https://openai.com/codex/).

## Results

![Agentic V3 — qualified configurations](charts/agentic-v3-final.svg)

| Machine | Selected model | Agentic V3 | Time |
| --- | --- | --- | --- |
| BMAX | Qwen 3.5 4B GGUF, Q8 | 30/30 × 3 | 66.76 s (median) |
| BMAX | Gemma 4 26B (historical) | 30/30 | 99.29 s (one run) |
| Mac M2 | Qwen 3.5 4B GGUF, Q4 KV | 30/30 | 86.75 s (median, 3 runs) |

[Strengths, weaknesses and model selection](docs/comparison.en.md) · [Final Mac results](machines/macbook-air-m2-24gb/advanced/final/README.en.md) · [BMAX final campaign](machines/bmax-b8a-pro/final/README.en.md) · [Historical BMAX data](results/data)

All durations are specific to this benchmark; model formats and timing boundaries differ. Gemma on Mac is qualified only for monitored short BugFix and Tool Calling tasks at 2K, not Agentic V3.

![Qwen KV cache comparison across both machines](charts/qwen-kv-comparison.en.svg)

Same GGUF artifact, 18/18 successful runs (30/30 each). Q8 is selected on BMAX; Q4 on Mac. LFM 3 1.7B is also qualified for the tested lightweight tool selection and V1 tasks on both machines; V3 remains at 12/30. Gemma's BMAX V3 result is historical and was not reproduced in the final campaign.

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
- `charts/`: final SVG summary charts.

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
