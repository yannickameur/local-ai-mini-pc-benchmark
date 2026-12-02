"""Render Docker tuning results alongside the prior instrumented V3 runs."""
import json
from statistics import mean, median

from campaign_macos import save
from docker_2g_macos import OUT
from report_advanced_macos import agent, metrics, table
from summarize_macos import memory_series


def read(path):
    return json.loads(path.read_text())


def main():
    timings = read(OUT / "docker-reference.json")["seconds"]
    baseline = {"minimum": min(timings), "maximum": max(timings),
                "mean": mean(timings), "median": median(timings)}
    v3, heavy = [], []
    for runner in ("mlx", "gguf"):
        for config, root in (("8 GiB", OUT.parents[1] / "results" / f"qwen-{runner}"),
                             ("2 GiB", OUT / f"docker2g-qwen-{runner}")):
            directory = root / "Agentic V3"
            run = directory / "run.json"
            if run.exists():
                status = read(run)
                row = {"runner": runner, "docker": config, "status": status["status"]}
                if status.get("report"):
                    row.update(agent(directory / status["report"]))
                    events = read(directory / "timings.json")
                    row["docker_validations"] = sum(event["kind"] == "docker_run" for event in events)
                    row["docker_total_seconds"] = row["docker_run_seconds"] + row["docker_rm_seconds"]
                    check = read(directory / "independent-validation.json")
                    row["independent_validation"] = {
                        field: check[field]["returncode"] for field in ("visible", "hidden")
                    }
                v3.append(row)
    for name in ("lfm24", "gemma26", "inkling"):
        prior_guard = None
        for family in ("load-4k", "cache-long"):
            directory = OUT / f"docker2g-{name}" / family
            if (directory / "run.json").exists():
                result = read(directory / "run.json")
                row = dict(model=result["model"], family=family, status=result["status"],
                           duration=result.get("wall_seconds"))
                if row["status"].endswith("_guard"):
                    prior_guard = row["status"]
                observed = memory_series(directory / "memory.log")
                for key in ("free_indicator_percent", "swap_used_bytes", "gpu_system_memory_bytes"):
                    values = [sample[key] for sample in observed if key in sample]
                    if values:
                        if key == "free_indicator_percent":
                            row[key] = min(values)
                        else:
                            row[key.removesuffix("_bytes") + "_gib"] = max(values) / 1024**3
                if (directory / "response.json").exists():
                    row.update(metrics([read(directory / "response.json")]))
                if result.get("quality"):
                    quality = result["quality"]
                    row["quality"] = (str(quality["exact"]) if "exact" in quality else
                                      f"{len(quality['detected'])}/3" if quality.get("detected") is not None
                                      else "invalid JSON schema")
                row["runner"] = next((entry.get("runner") for entry in result.get("resident", [])), None)
            else:
                row = dict(model=name, family=family, status=f"not run after {prior_guard}" if prior_guard else "pending")
            heavy.append(row)
    save(OUT / "summary.json", {"automated_docker_seconds": baseline, "v3": v3, "memory_qualification": heavy})
    for french in (True, False):
        name = "README.md" if french else "README.en.md"
        page = OUT.parent / name
        prefix = page.read_text().split("<!-- measurements -->", 1)[0].rstrip()
        probes = ", ".join(f"{n:.3f}" for n in timings)
        lead = (f"Contrôle automatisé (s) : {probes}. Moyenne {baseline['mean']:.4f} s, médiane {baseline['median']:.4f} s."
                if french else f"Automated probe (s): {probes}. Mean {baseline['mean']:.4f} s, median {baseline['median']:.4f} s.")
        agent_table = table(("Runner", "Docker", "Statut" if french else "Status", "Total s", "Ollama s",
                             "Docker run s", "Docker rm s", "Docker total s", "HTTP open s", "HTTP read s", "Req.", "Out", "V / H"),
                            [dict(row, score=f"{row['visible']} / {row['hidden']}") if "visible" in row else row for row in v3],
                            ("runner", "docker", "status", "wall_seconds", "total_duration", "docker_run_seconds",
                             "docker_rm_seconds", "docker_total_seconds", "http_open_seconds", "http_read_seconds", "requests", "eval_count", "score"))
        heavy_table = table(("Modèle" if french else "Model", "Épreuve" if french else "Test", "Statut" if french else "Status",
                             "Runner", "s", "RAM min. %", "Swap GiB", "GPU GiB", "Score"),
                            heavy, ("model", "family", "status", "runner", "duration", "free_indicator_percent",
                                    "swap_used_gib", "gpu_system_memory_gib", "quality"))
        page.write_text(f"{prefix}\n\n<!-- measurements -->\n\n{lead}\n\n{agent_table}\n\n{heavy_table}\n")


if __name__ == "__main__":
    main()
