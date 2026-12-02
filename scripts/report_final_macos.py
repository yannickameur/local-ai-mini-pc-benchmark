"""Summarize cache trials and Gemma qualification from raw outputs."""
import csv
import json
import re
from statistics import median

from campaign_macos import save
from final_macos import OUT, TASKS
from report_advanced_macos import agent, metrics, table
from summarize_macos import memory_series


def read(path):
    return json.loads(path.read_text())


def attempts():
    rows = []
    for path in sorted(OUT.glob("*/*/run.json")):
        record = read(path)
        root = path.parent
        name = root.parent.name
        row = dict(profile=name, model=record["model"], family=record["family"], status=record["status"],
                   wall_seconds=record.get("wall_seconds"),
                   context=int(name.rsplit("-", 1)[-1]) if "gemma" in name else 32768)
        evidence = root.parent / "runner-evidence.log"
        if evidence.exists():
            text = evidence.read_text()
            kv = re.search(r"llama_kv_cache: size =\s+([0-9.]+) MiB.*K \(([^)]+)\).*V \(([^)]+)\)", text)
            flash = re.search(r"llama_context: flash_attn\s*=\s*(\w+)", text)
            if kv:
                row.update(kv_mib=float(kv[1]), k_type=kv[2], v_type=kv[3])
            if flash:
                row["flash"] = flash[1]
        if record.get("report"):
            report = root / record["report"]
            if row["family"] == "Agentic V3":
                row.update(agent(report))
                verified = read(root / "independent-validation.json")
                row["independent_pass"] = (
                    all(verified[key]["returncode"] == 0 for key in ("visible", "hidden"))
                    and verified["public_function_signatures_match"] and verified["test_fixtures_unchanged"]
                )
                row["score"] = f"{row['visible']}/20 + {row['hidden']}/10"
                if "docker_run_seconds" in row:
                    row["docker_total_seconds"] = row["docker_run_seconds"] + row["docker_rm_seconds"]
            elif row["family"] == "Tool Calling":
                checks = read(report)
                row["score"] = f"{sum(x['passed'] for x in checks)}/{len(checks)}"
        if (root / "response.json").exists():
            row.update(metrics([read(root / "response.json")]))
        quality = record.get("quality", {})
        if "exact" in quality:
            row["score"] = str(quality["exact"])
        if row["family"] == "BugFix" and quality:
            log = quality.get("reference_tests", {}).get("output", "")
            cases = re.search(r"Ran (\d+) tests?", log)
            row["score"] = (f"{sum(line.endswith(' ... ok') for line in log.splitlines())}/{cases[1]}"
                            if cases else "no runnable output")
        samples = memory_series(root / "memory.log")
        for key in ("free_indicator_percent", "swap_used_bytes", "gpu_system_memory_bytes"):
            observed = [sample[key] for sample in samples if key in sample]
            if observed:
                if key == "free_indicator_percent":
                    row["free_min_percent"] = min(observed)
                else:
                    row[key.removesuffix("_bytes") + "_peak_gib"] = max(observed) / 1024**3
        rows.append(row)
    return rows


def main():
    rows = attempts()
    groups = []
    for cache in ("f16", "q8_0", "q4_0"):
        trials = [r for r in rows if r["profile"].startswith(f"final-qwen-{cache}-")]
        good = [r for r in trials if r.get("flash") == "enabled" and r.get("k_type") == cache
                and r.get("v_type") == cache and r.get("visible") is not None]
        stats = {"cache": cache, "attempted": len(trials), "verified_cache_results": len(good),
                 "qualified": sum(bool(r.get("qualified") and r.get("independent_pass")) for r in good)}
        for key in ("wall_seconds", "docker_total_seconds", "decode_tps", "kv_mib", "eval_count"):
            values = [r[key] for r in good if key in r]
            if values:
                stats.update({f"{key}_median": median(values), f"{key}_min": min(values), f"{key}_max": max(values)})
        groups.append(stats)
    stop_file = OUT / "gemma-escalation.json"
    stop = read(stop_file) if stop_file.exists() else None
    pending = []
    observed = {(row["profile"], row["family"]) for row in rows}
    contexts = (2048, 4096, 8192, 16384, 32768) if (OUT / "final-gemma-2048").exists() else (4096, 8192, 16384, 32768)
    for context in contexts:
        tasks = TASKS if context in (2048, 4096, 32768) else ("load-4k",)
        for family in tasks:
            if (f"final-gemma-{context}", family) not in observed:
                pending.append({"context": context, "family": family,
                                "status": "not_run_after_guard" if stop else "pending"})
    save(OUT / "summary.json", {"qwen": groups, "trials": rows, "gemma_not_run": pending, "gemma_guard": stop})
    with (OUT / "runs.csv").open("w") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(dict.fromkeys(k for row in rows for k in row)), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    for french in (True, False):
        page = OUT.parent / ("README.md" if french else "README.en.md")
        text = page.read_text().split("<!-- measurements -->", 1)[0].rstrip()
        qwen = table(("Cache", "Essais" if french else "Trials", "Cache vérifié" if french else "Verified cache",
                      "Qualifiés" if french else "Qualified", "KV Mio", "Médiane s" if french else "Median s", "Min s", "Max s"),
                     groups, ("cache", "attempted", "verified_cache_results", "qualified", "kv_mib_median",
                              "wall_seconds_median", "wall_seconds_min", "wall_seconds_max"))
        gemma_rows = [r for r in rows if "gemma" in r["profile"]] + pending
        load_label = "Sonde de chargement" if french else "Load probe"
        gemma_rows = [dict(r, family=load_label) if r["family"] == "load-4k" else r for r in gemma_rows]
        gemma = table(("Contexte", "Épreuve" if french else "Test", "Statut" if french else "Status",
                       "Durée s" if french else "Wall s", "Mémoire min. %" if french else "Memory min. %", "Score"),
                      gemma_rows,
                      ("context", "family", "status", "wall_seconds", "free_min_percent", "score"))
        page.write_text(f"{text}\n\n<!-- measurements -->\n\n{qwen}\n\n{gemma}\n")


if __name__ == "__main__":
    main()
