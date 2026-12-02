# MacBook Air M2 (2022), 24 GiB

[Français](README.md) | English

Mac14,2, Apple M2 ARM64, 8 CPU cores (4 performance and 4 efficiency), 10 GPU cores, 24 GiB unified memory and a 1 TB SSD. macOS 27.2.1 (26B131), Darwin 27.2.0, Ollama 0.40.19, Python 3.9.6 and Docker Desktop 29.10.1 (ARM64 Linux VM). Inventory taken on AC power with Low Power Mode off. Passive cooling can limit sustained throughput. The initial `pmset` check reported no recorded thermal warning and did not measure clock throttling. [Apple technical specifications](https://support.apple.com/en-us/111867)

## Configuration and results

- [Metal qualification and pre-campaign tuning](apple-silicon.en.md).
- [Hardware JSON](hardware.json) and [observed configuration](configuration.json).
- [Historical Jarvis matrix](historical-matrix.csv) and [56-combination tracker](results/campaign-state.json).
- [Individual measurements](results/runs.csv), [JSON aggregates](results/summary.json), [logs and responses](results/data), [memory samples](results/memory.csv) and [charts](charts).
- [Comparison](../../docs/comparison.en.md).

The campaign issues sequential local requests, with a 4,096 context for LRU and 32,768 for other tasks. Qwen used MLX on GPU with NVFP4 safetensors. The Jarvis archive has no model digest for this comparison. The initial server retained its settings. Qualification verified that temporary servers received the Flash Attention and Q8 KV options. Their effect in the MLX runner was unverified. Results include the profile used.

## Reproduction

From the repository root with local Ollama on port 11434, Docker and `python:3.12-slim` available.

```bash
python3 scripts/run_macos_campaign.py --plan-only
python3 scripts/run_macos_campaign.py --historical-only
python3 scripts/run_macos_campaign.py
python3 scripts/summarize_macos.py
python3 scripts/chart_macos.py
```

Chart generation requires Matplotlib. Each attempt has its own directory. An unloaded model can still benefit from the filesystem cache. `phase_requested` records the intended state. Inspect load duration to verify the observed state. Inference and full-run durations are stored separately.

Python tests run in Docker’s Linux VM with networking disabled, a read-only mount and the historical resource limits. Agentic V1 keeps the original project and five tests and uses a Docker adapter. BugFix uses a new independent eight-case suite. Tool Calling scores structured calls without executing tools. Long context uses the original Jarvis corpus. Automatic scoring checks the three known expressions and records Markdown fences separately.

Qualification reserves 3 GiB below the Metal recommendation, yielding a model weight ceiling of 15,848,439,808 bytes. A job skipped at that ceiling has no measured compatibility outcome. The tracker stops if the `memory_pressure -Q` free indicator drops below 15%, macOS reports a CPU speed cap, or disk space drops below 30 GiB. The macOS indicator differs from Linux `MemAvailable` and PSI. `vm_stat` supplies the actual page size. Swap counters are cumulative and `vm.swapusage` describes current occupancy. GPU clocks and power were not measured.

[Complementary campaign · V3, MLX and GGUF, memory and cache](advanced/README.en.md)
