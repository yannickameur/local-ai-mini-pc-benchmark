"""Generate multi-machine PNG and SVG charts from the committed CSV data."""
import csv
import json
import re
from collections import defaultdict
from pathlib import Path
from statistics import median

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
MACHINE = ROOT / "machines/macbook-air-m2-24gb"
RESULTS = MACHINE / "results"
CHARTS = MACHINE / "charts"
LABELS = {
    "qwen3.5:4b": "Qwen 3.5 4B", "gemma4:26b-a4b": "Gemma 4 26B",
    "lfm2.5:24b": "LFM 2.5 24B", "lfm2.5:8b": "LFM 2.5 8B",
    "lfm3:1.7b": "LFM 3 1.7B", "devstral-small-2:24b": "Devstral Small 2 24B",
    "muse-glimmer:30b": "Muse Glimmer 30B",
    "hf.co/axteam/Nanbeige4.3-33B-GGUF:Q4_K_M": "Nanbeige 4.3 33B Q4",
}
COLOR = {"Jarvis": "#414ca3", "MacBook Air M2": "#00816e"}


def csv_rows(file):
    with file.open() as stream:
        return list(csv.DictReader(stream))


def metrics(rows, family, key):
    groups = defaultdict(list)
    for row in rows:
        if row["family"] == family and row["status"] == "completed" and row.get(key):
            groups[LABELS[row["model"]]].append(float(row[key]))
    return {key: median(values) for key, values in groups.items()}


def finish(fig, filename):
    for suffix in ("png", "svg"):
        path = CHARTS / f"{filename}.{suffix}"
        fig.savefig(path, bbox_inches="tight", dpi=180)
        if suffix == "svg":
            path.write_text("".join(line.rstrip() + "\n" for line in path.read_text().splitlines()))
    plt.close(fig)


def bars(filename, title, unit, sources, labels=None):
    labels = labels or list(dict.fromkeys(label for values in sources.values() for label in values))
    fig, axis = plt.subplots(figsize=(9, max(2.6, len(labels) * 0.53 + 1.3)))
    for index, (machine, values) in enumerate(sources.items()):
        offset = (index - (len(sources) - 1) / 2) * 0.30
        available = [(i + offset, values[label]) for i, label in enumerate(labels) if label in values]
        if available:
            y, x = zip(*available)
            axis.barh(y, x, height=0.28, color=COLOR[machine], label=machine)
    axis.set(title=title, xlabel=unit, yticks=list(range(len(labels))), yticklabels=labels)
    axis.invert_yaxis()
    axis.grid(axis="x", alpha=0.2)
    if axis.has_data():
        axis.legend(loc="best")
    else:
        axis.text(0.5, 0.5, "No measured values", transform=axis.transAxes, ha="center")
    finish(fig, filename)


def main():
    CHARTS.mkdir(exist_ok=True)
    rows = csv_rows(RESULTS / "runs.csv")
    historical = ROOT / "results/data"
    jarvis_lru = {row["model"]: float(row["generation_tokens_per_second"])
                  for row in csv_rows(historical / "generation-lru.csv")}
    local_lru = metrics(rows, "LRU", "generation_tps")
    both = {"Jarvis": jarvis_lru, "MacBook Air M2": local_lru}
    bars("generation", "LRU generation throughput", "Generated tokens/s", both, list(LABELS.values()))
    overlap = [label for label in LABELS.values() if label in local_lru]
    bars("paired-generation", "LRU models measured on both machines", "Generated tokens/s",
         {machine: {k: v for k, v in values.items() if k in overlap} for machine, values in both.items()})
    agentic = {row["model"]: float(row["wall_seconds"]) for row in csv_rows(historical / "agentic-v3.csv")
               if row["local_requests"]}
    bars("agentic-v3", "Agentic V3 duration", "Seconds, including local Docker validations",
         {"Jarvis": agentic, "MacBook Air M2": metrics(rows, "Agentic V3", "agent_wall_seconds")})
    cold = [row for row in rows if row["phase_requested"] == "unloaded" and row.get("prompt_eval_cached_count") == "0"]
    archived_long_context = {}
    prefixes = {"Qwen 3.5 4B": "qwen35-4b", "Gemma 4 26B": "gemma4",
                "LFM 2.5 24B": "lfm25-24b", "LFM 2.5 8B": "lfm25-8b", "LFM 3 1.7B": "lfm3-17b"}
    for label, prefix in prefixes.items():
        log = ROOT / f"results/logs/benchmark-{prefix}-long-context-result.log"
        match = re.search(r"prompt eval rate:\s+([0-9.]+)", log.read_text())
        if match:
            archived_long_context[label] = float(match[1])
    bars("long-context", "Long-context prompt processing without prompt cache", "Prompt tokens/s",
         {"Jarvis": archived_long_context, "MacBook Air M2": metrics(cold, "long-context", "ingestion_tps")},
         list(LABELS.values()))
    aligned = [row for row in rows if row["context"] == "4096"]
    load = metrics(aligned, "apple-load", "load_duration")
    bars("load", "Model load under 4K qualification", "Seconds",
         {"MacBook Air M2": {label: n / 1e9 for label, n in load.items()}}, list(LABELS.values()))
    known = defaultdict(list)
    for row in rows:
        if row.get("total") and int(row["total"]):
            label = f"{LABELS[row['model']]} / {row['family']}"
            known[label].append(100 * int(row["passed"]) / int(row["total"]))
    bars("functional", "MacBook Air output and test scores", "Percent of scored cases",
         {"MacBook Air M2": {label: median(scores) for label, scores in known.items()}})
    fig, axis = plt.subplots(figsize=(9, 4))
    samples = defaultdict(list)
    for row in csv_rows(RESULTS / "memory.csv"):
        if row.get("free_indicator_percent"):
            samples[row["run_id"]].append((int(row["sample"]), float(row["free_indicator_percent"])))
    exemplars = {
        row["run_id"]: f"{LABELS[row['model']]} / {row['family']} / {row['repetition']}"
        for row in rows
        if row.get("memory_samples") and (
            row["family"] == "apple-baseline-lru" or row["family"] == "apple-load"
            and row["context"] == "4096" or row["family"] == "long-context"
            and row["phase_requested"] == "unloaded" and row["profile"] == "single-model"
        )}
    for run_id, label in exemplars.items():
        if run_id in samples:
            x, y = zip(*samples[run_id])
            axis.plot(x, y, linewidth=1, label=label)
    axis.set(title="macOS memory indicator", xlabel="Sample index (approximately one second apart)",
             ylabel="System-wide memory free indicator (%)")
    if exemplars:
        axis.legend(fontsize=7, loc="best")
    finish(fig, "memory")
    context = {row["allocated_context"]: float(row["generation_tokens_per_second_reported"])
               for row in csv_rows(historical / "gemma-context.csv")}
    bars("context", "Gemma short prompt by allocated context", "Generated tokens/s",
         {"Jarvis": context}, list(context))
    bars("kv", "Jarvis Gemma 4K main KV buffers (historical)", "MiB, two main buffers",
         {"Jarvis": {"Flash Attention / FP16": 380, "Flash Attention / Q8": 201.88}})
    qualification_short = [row for row in rows if row["family"] == "apple-profile-short"
                           and row["status"] == "completed"]
    if qualification_short:
        contexts = {row["profile"].removeprefix("context-"): float(row["load_duration"]) / 1e9
                    for row in qualification_short
                    if row["profile"].startswith("context-") and row.get("load_duration")}
        bars("apple-context-load", "Qwen short control by allocated context", "Model load, seconds",
             {"MacBook Air M2": contexts}, sorted(contexts, key=int))
        cache = {row["profile"]: float(row["wall_seconds"]) for row in qualification_short
                 if row["profile"] in {"single-model", "flash", "fp16", "q8"} and row.get("wall_seconds")}
        bars("apple-cache-settings", "Qwen short control by requested server settings", "Full run, seconds",
             {"MacBook Air M2": cache})
    thermal = sorted((row for row in rows if row["family"] == "apple-sustained" and row.get("generation_tps")),
                     key=lambda row: int(row["repetition"]))
    continuous = [row for row in thermal if row["profile"] == "single-model-awake"]
    if continuous:
        thermal = continuous
    else:
        thermal = [row for row in thermal if row["profile"] == "single-model"]
    if thermal:
        fig, axis = plt.subplots(figsize=(8, 3.5))
        axis.plot([int(row["repetition"]) for row in thermal],
                  [float(row["generation_tps"]) for row in thermal], marker="o", color=COLOR["MacBook Air M2"])
        axis.set(title="Continuous Qwen generation" if continuous else "Qwen generations with system sleep intervals", xlabel="Generation", ylabel="Generated tokens/s")
        axis.grid(alpha=0.25)
        finish(fig, "apple-sustained")
    if continuous:
        from datetime import datetime

        ids = {row["run_id"] for row in continuous}
        resource = [row for row in csv_rows(RESULTS / "memory.csv") if row["run_id"] in ids]
        resource.sort(key=lambda row: row["timestamp"])
        first = datetime.fromisoformat(resource[0]["timestamp"].replace("Z", "+00:00"))
        fig, axis = plt.subplots(figsize=(8, 3.5))
        for key, label, style in (
            ("gpu_system_memory_bytes", "GPU memory, system-wide", "-"),
            ("ollama_rss_sum_bytes", "Ollama process RSS sum", "--"),
        ):
            points = [((datetime.fromisoformat(row["timestamp"].replace("Z", "+00:00")) - first).total_seconds(),
                       int(row[key]) / 1024**3) for row in resource if row.get(key)]
            if points:
                x, y = zip(*points)
                axis.plot(x, y, style, label=label)
        axis.set(title="Observed memory during awake Qwen sequence", xlabel="Seconds from first sample",
                 ylabel="GiB")
        axis.legend(loc="best")
        axis.grid(alpha=0.25)
        finish(fig, "apple-sustained-memory")
    state = json.loads((RESULTS / "campaign-state.json").read_text())
    fig, axis = plt.subplots(figsize=(8, 5))
    for i, (model, label) in enumerate(LABELS.items()):
        runs = [row for row in rows if row["model"] == model and row["status"] == "completed"]
        mac = "Local task completed" if runs else state["jobs"][model + " / LRU"]["reason"].replace("_", " ")
        axis.text(0, i, label, va="center")
        axis.text(0.52, i, "LRU measured", va="center", color=COLOR["Jarvis"])
        axis.text(1.0, i, mac, va="center", color=COLOR["MacBook Air M2"])
    axis.set(xlim=(0, 1.65), ylim=(len(LABELS) - 0.5, -1.5), title="Observed model availability")
    axis.text(0.52, -1, "Jarvis", fontweight="bold")
    axis.text(1.0, -1, "MacBook Air M2", fontweight="bold")
    axis.axis("off")
    finish(fig, "compatibility")


if __name__ == "__main__":
    main()
