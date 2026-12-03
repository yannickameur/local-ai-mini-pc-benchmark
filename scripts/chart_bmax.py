"""Generate published BMAX cache and cross-machine Agentic V3 timing charts."""
import csv
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from report_bmax import OUT, ROOT


def save(fig, path):
    fig.savefig(path, metadata={"Date": None}, bbox_inches="tight", pad_inches=0.2)
    plt.close(fig)
    path.write_text("".join(line.rstrip() + "\n" for line in path.read_text().splitlines()))


def main():
    data = json.loads((OUT / "summary.json").read_text())
    plt.rcParams.update({"svg.hashsalt": "bmax-benchmark", "svg.fonttype": "none", "font.family": "DejaVu Sans"})
    cache_names = {"f16": "FP16", "q8_0": "Q8", "q4_0": "Q4"}

    fig, (timing, memory) = plt.subplots(1, 2, figsize=(8.8, 3.4))
    groups = data["qwen"]
    for index, group in enumerate(groups):
        trials = [row for row in data["runs"] if row["id"].startswith("qwen-")
                  and row["cache"] == group["cache"] and "wall_seconds" in row]
        for offset, row in enumerate(trials):
            confirmed = row["flash"] == "enabled" and row["k_type"] == row["v_type"] == group["cache"]
            valid = row["qualified"] and confirmed
            timing.scatter(index + (offset - 1) * 0.13, row["wall_seconds"],
                           marker="o" if valid else "x", color="#2563eb" if valid else "#ba5a2c")
        if "kv_mib" in group:
            memory.bar(index, group["kv_mib"], width=0.56, color="#2563eb")
    for axis in (timing, memory):
        axis.set_xticks(range(len(groups)), [cache_names[g["cache"]] for g in groups])
        axis.grid(axis="y", alpha=0.22)
    timing.set(title="V3 duration, individual runs", ylabel="Seconds")
    memory.set(title="Confirmed main KV allocation", ylabel="MiB")
    fig.suptitle("BMAX · Qwen 3.5 4B GGUF · Vulkan · 32K")
    fig.text(0.5, 0.01, "Circle: qualified and profile confirmed · Cross: other measured run",
             ha="center", fontsize=8)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    save(fig, OUT / "qwen-kv.svg")

    mac = json.loads((ROOT / "machines/macbook-air-m2-24gb/advanced/final/results/summary.json").read_text())
    mac_q4 = next(group for group in mac["qwen"] if group["cache"] == "q4_0")
    mac_trials = [row["wall_seconds"] for row in mac["trials"] if row["profile"].startswith("final-qwen-q4_0-")
                  and row.get("qualified") and row.get("independent_pass")]
    assert len(mac_trials) == 3
    with (ROOT / "results/data/agentic-v3.csv").open() as stream:
        historical = {row["model"]: float(row["wall_seconds"]) for row in csv.DictReader(stream)}
    rows = []
    for model, label, old in (("qwen", "Qwen GGUF", "Qwen 3.5 4B"), ("gemma", "Gemma 4 26B", "Gemma 4 26B")):
        selected = data["selected"].get(model)
        if selected:
            group = next(group for group in data[model] if group["cache"] == selected)
            rows.append((f"BMAX · {label} {cache_names[selected]} (n=3)", group["median_seconds"],
                         group["range_seconds"], "#2563eb"))
        else:
            rows.append((f"BMAX · {old} (historical, n=1)", historical[old], None, "#2563eb"))
    rows.append(("MacBook Air M2 · Qwen GGUF Q4 (n=3)", mac_q4["wall_seconds_median"],
                 [min(mac_trials), max(mac_trials)], "#059669"))
    rows.append(("Cloud · GPT-5.6 Luna Low (n=1)", historical["GPT-5.6 Luna Low"], None, "#64748b"))
    fig, axis = plt.subplots(figsize=(9.5, 3.5))
    for index, (label, duration, bounds, color) in enumerate(rows):
        axis.barh(index, duration, color=color, height=0.56)
        if bounds:
            axis.errorbar(duration, index, xerr=[[duration - bounds[0]], [bounds[1] - duration]],
                          color="#0f172a", capsize=4)
        axis.text((bounds[1] if bounds else duration) + 2, index, f"{duration:.2f} s", va="center")
    axis.set_yticks(range(len(rows)), [row[0] for row in rows])
    axis.set(xlim=(0, max((row[2][1] if row[2] else row[1]) for row in rows) + 18),
             xlabel="Wall time (s) · all shown configurations pass 30/30")
    axis.invert_yaxis()
    axis.grid(axis="x", alpha=0.22)
    fig.suptitle("Agentic V3 — qualified configurations")
    fig.text(0.5, 0.01, "Whiskers show observed ranges. Timing boundaries differ between campaigns.",
             ha="center", fontsize=8)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    save(fig, ROOT / "charts/agentic-v3-final.svg")


if __name__ == "__main__":
    main()
