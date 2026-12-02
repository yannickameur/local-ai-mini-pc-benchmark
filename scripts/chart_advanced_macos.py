"""Generate complementary charts from the advanced JSON summary."""
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from report_advanced_macos import OUT

DEST = OUT.parent / "charts"


def save(fig, name):
    for extension in ("png", "svg"):
        path = DEST / f"{name}.{extension}"
        fig.savefig(path, bbox_inches="tight", dpi=180)
        if extension == "svg":
            path.write_text("".join(line.rstrip() + "\n" for line in path.read_text().splitlines()))
    plt.close(fig)


def time_chart(rows):
    mac = sorted((row for row in rows if row["machine"] == "Mac"), key=lambda row: row["wall_seconds"])
    chosen = [next(row for row in rows if row["machine"] == "Jarvis"), mac[len(mac) // 2]]
    labels = ["Jarvis", "Mac M2, median run"]
    keys = [("load_duration", "Model load", "#9294b6"),
            ("prompt_eval_duration", "Prompt processing", "#4b5fb6"),
            ("eval_duration", "Generation", "#00816e"),
            ("outside_ollama_seconds", "Outside Ollama timing", "#ac6a35")]
    fig, axis = plt.subplots(figsize=(8, 2.8))
    left = [0.0, 0.0]
    for key, label, color in keys:
        values = [row[key] for row in chosen]
        axis.barh(labels, values, left=left, label=label, color=color)
        left = [before + value for before, value in zip(left, values)]
    axis.invert_yaxis()
    axis.set(title="Historical Qwen Agentic V3 time decomposition", xlabel="Seconds")
    axis.legend(loc="lower center", bbox_to_anchor=(0.5, -0.57), ncol=2)
    save(fig, "v3-time")


def profile_chart(rows, family, key, title, xlabel, filename, factor=1):
    available = [row for row in rows if row["family"] == family and row.get(key) is not None]
    if not available:
        return
    fig, axis = plt.subplots(figsize=(8, 0.42 * len(available) + 2.1))
    axis.barh([row["group"] for row in available], [row[key] / factor for row in available],
              color=["#4b5fb6" if "gguf" in row["group"] else "#00816e" for row in available])
    axis.invert_yaxis()
    axis.grid(axis="x", alpha=0.25)
    axis.set(title=title, xlabel=xlabel)
    save(fig, filename)


def main():
    DEST.mkdir(exist_ok=True)
    data = json.loads((OUT / "summary.json").read_text())
    rows = data["advanced_runs"]
    time_chart(data["historical_v3"])
    profile_chart(rows, "cache-long", "gpu_system_memory_bytes_max",
                  "Long-prompt GPU memory by requested setting", "System-wide peak, GiB", "cache-memory", 1024**3)
    profile_chart(rows, "cache-decode", "decode_tps",
                  "Decode control by requested cache setting", "Generated tokens/s", "cache-decode")
    profile_chart(rows, "Agentic V3", "wall_seconds",
                  "Instrumented Agentic V3 runs", "Seconds, internal suite", "v3-comparison")


if __name__ == "__main__":
    main()
