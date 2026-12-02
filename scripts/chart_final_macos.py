"""Plot the individual Agentic V3 trials and confirmed KV allocations."""
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from final_macos import OUT


def main():
    data = json.loads((OUT / "summary.json").read_text())
    destination = OUT.parent / "charts"
    destination.mkdir(exist_ok=True)
    fig, (timing, memory) = plt.subplots(1, 2, figsize=(9, 3.8))
    groups = data["qwen"]
    for index, group in enumerate(groups):
        cache = group["cache"]
        trials = [r for r in data["trials"] if r["profile"].startswith(f"final-qwen-{cache}-")
                  and r.get("flash") == "enabled" and r.get("k_type") == cache and r.get("v_type") == cache]
        for offset, row in enumerate(trials):
            if "visible" in row:
                valid = row.get("qualified") and row.get("independent_pass")
                timing.scatter(index + (offset - 1) * 0.12, row["wall_seconds"],
                               marker="o" if valid else "x", color="#00816e" if valid else "#ba5a2c")
        if "kv_mib_median" in group:
            memory.bar(index, group["kv_mib_median"], width=0.58, color="#4b5fb6")
    for axis in (timing, memory):
        axis.set_xticks(range(len(groups)), [g["cache"] for g in groups])
        axis.grid(axis="y", alpha=0.2)
    timing.set(title="V3 duration, individual runs", ylabel="Seconds")
    memory.set(title="Confirmed main KV allocation", ylabel="MiB")
    fig.suptitle("Qwen GGUF · Metal · Flash Attention · 32,768 context")
    fig.text(0.5, 0.005, "Circle: qualified · Cross: failed qualification · Missing points: no verified result",
             ha="center", fontsize=8)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    for extension in ("png", "svg"):
        path = destination / f"qwen-v3-cache.{extension}"
        fig.savefig(path, dpi=180, bbox_inches="tight")
        if extension == "svg":
            path.write_text("".join(line.rstrip() + "\n" for line in path.read_text().splitlines()))


if __name__ == "__main__":
    main()
