"""Recompute the complementary measurements and render bilingual tables."""
import csv
import json
import re

from advanced_macos import FAMILIES, OUT
from campaign_macos import MACHINE, ROOT, save
from score_macos import score_context
from summarize_macos import memory_series

METRICS = ("total_duration", "load_duration", "prompt_eval_duration", "eval_duration",
           "prompt_eval_count", "prompt_eval_cached_count", "eval_count")


def metrics(records):
    values = {}
    for key in METRICS:
        candidates = [r.get(key) for r in records]
        if candidates and all(value is not None for value in candidates):
            total = sum(candidates)
            values[key] = total / 1e9 if key.endswith("duration") else total
    if values.get("eval_duration") and "eval_count" in values:
        values["decode_tps"] = values["eval_count"] / values["eval_duration"]
    if "prompt_eval_count" in values and "prompt_eval_cached_count" in values:
        values["uncached_tokens"] = values["prompt_eval_count"] - values["prompt_eval_cached_count"]
    return values


def agent(path):
    report = json.loads(path.read_text())
    steps = report["trace"]
    replies = [step["response"] for step in steps if "response" in step]
    row = metrics(replies)
    row.update(wall_seconds=report["duration"], requests=len(steps), responses=len(replies),
               tools=sum(len(step.get("executions", [])) for step in steps),
               tool_tests=sum(call["tool"] == "run_tests" for step in steps for call in step.get("executions", [])),
               visible=report["final_tests"]["passed"], hidden=report.get("hidden_tests", {}).get("passed"),
               reason=report.get("stop_reason"), qualified=report.get("qualified"))
    if "total_duration" in row:
        row["outside_ollama_seconds"] = row["wall_seconds"] - row["total_duration"]
    timing = path.with_name("timings.json")
    if timing.exists():
        events = json.loads(timing.read_text())
        for kind in sorted({event["kind"] for event in events}):
            row[kind + "_seconds"] = sum(event["seconds"] for event in events if event["kind"] == kind)
    return row


def rows_for_runs():
    rows = []
    for path in sorted(OUT.glob("*/*/run.json")):
        record = json.loads(path.read_text())
        directory = path.parent
        row = dict(group=directory.parent.name, family=record["family"], model=record["model"],
                   status=record["status"], wall_seconds=record.get("wall_seconds"))
        report = record.get("report")
        if report:
            target = directory / report
            if record["family"] == "Agentic V3":
                row.update(agent(target))
            elif record["family"] == "Tool Calling":
                checks = json.loads(target.read_text())
                row["score"] = f"{sum(x['passed'] for x in checks)}/{len(checks)}"
        response = directory / "response.json"
        if response.exists():
            result = json.loads(response.read_text())
            row.update(metrics([result]))
            row["stop"] = result.get("done_reason")
            if record["family"] in {"cache-long", "long-context"}:
                score = score_context(result["response"])
                row["strict_json"] = score["strict_json"]
                row["anomalies"] = len(score["detected"]) if score["detected"] is not None else None
        partial = directory / "response.ndjson"
        if partial.exists():
            chunks = []
            for line in partial.read_text().splitlines():
                try:
                    chunks.append(json.loads(line))
                except ValueError:
                    continue
            row["thinking_events"] = sum(bool(chunk.get("thinking")) for chunk in chunks)
            row["answer_events"] = sum(bool(chunk.get("response")) for chunk in chunks)
        if record["family"] in {"Agentic V1", "Agentic V2"} and report:
            raw = json.loads((directory / report).read_text())
            tests = raw["final_tests"]
            total = tests.get("count")
            passed = tests.get("passed")
            if total is None:
                scan = re.search(r"Ran (\d+) tests?", tests["output"])
                total = int(scan[1]) if scan else None
                passed = sum(line.endswith(" ... ok") for line in tests["output"].splitlines())
            if total is not None:
                row["score"] = f"{passed}/{total}"
        row["quality"] = record.get("quality")
        deferred = directory / "deferred-tests.json"
        if deferred.exists():
            row["quality"] = json.loads(deferred.read_text())
        quality = row["quality"] or {}
        for role in ("model_tests", "reference_tests", "independent_tests"):
            if role in quality:
                raw_output = quality[role].get("output") or ""
                cases = re.search(r"Ran (\d+) tests?", raw_output)
                if cases:
                    ok = sum(line.endswith(" ... ok") for line in raw_output.splitlines())
                    row[role + "_score"] = f"{ok}/{cases[1]}"
        if row.get("reference_tests_score"):
            row["score"] = row["reference_tests_score"]
        if row.get("visible") is not None and row.get("hidden") is not None:
            row["score"] = f"{row['visible']}/20 + {row['hidden']}/10"
        if row.get("anomalies") is not None:
            row["score"] = f"{row['anomalies']}/3"

        row["runner"] = next(((item.get("runner") or item.get("details", {}).get("runner")) for item in record.get("resident", [])), None)
        samples = memory_series(directory / "memory.log")
        for key in ("free_indicator_percent", "swap_used_bytes", "gpu_system_memory_bytes", "ollama_rss_sum_bytes"):
            observed = [sample[key] for sample in samples if key in sample]
            if observed:
                row[key + "_min"] = min(observed)
                row[key + "_max"] = max(observed)
        rows.append(row)
    return rows


def fmt(value):
    return "—" if value is None else f"{value:.2f}" if isinstance(value, float) else str(value)


def table(headers, rows, fields):
    return "\n".join(["| " + " | ".join(headers) + " |", "| " + " | ".join("---" for _ in fields) + " |",
                      *("| " + " | ".join(fmt(row.get(key)) for key in fields) + " |" for row in rows)])


def main():
    historical = [dict(machine="Jarvis", **agent(ROOT / "results/logs/qwen3.5-4b-agentic-v3.json"))]
    historical += [dict(machine="Mac", **agent(path)) for path in sorted(
        (MACHINE / "results/data").glob("*/qwen3.5-4b-agentic-v3.json"))]
    rows = rows_for_runs()
    cache_profiles = []
    for directory in sorted(OUT.glob("cache-*")):
        evidence = directory / "runner-evidence.log"
        text = evidence.read_text() if evidence.exists() else ""
        types = sorted(set(re.findall(r" K \(([^)]+)\):", text)))
        flash = sorted(set(re.findall(r"llama_context: flash_attn\s*=\s*(\w+)", text)))
        sizes = sorted({float(value) for value in re.findall(r"llama_kv_cache: size =\s+([0-9.]+) MiB", text)})
        cache_profiles.append({"profile": directory.name, "effective_k_types": ", ".join(types) or None,
                               "runner_flash": ", ".join(flash) or None,
                               "kv_buffer_mib": ", ".join(f"{size:g}" for size in sizes) or None})
    snapshots = []
    for name in ("docker-off", "docker-off-paired", "docker-on"):
        path = OUT / f"{name}.json"
        if path.exists():
            sample = json.loads(path.read_text())
            match = re.search(r"free percentage: (\d+)%", sample.get("pressure") or "")
            snapshots.append({"state": name, "free_percent": int(match[1]) if match else None,
                              "docker_rss_mib": sum(sample["docker_process_rss_kib"]) / 1024,
                              "vm_bytes": str(sample.get("docker_vm_configured_bytes") or "").strip() or None,
                              "swap": (sample.get("swap") or "").split(" (encrypted)")[0].strip()})
    expected = {"qwen-mlx": tuple(FAMILIES), "qwen-gguf": tuple(FAMILIES),
                "inkling-qualified": (*FAMILIES, "Agentic V1", "Agentic V2"),
                "inkling-docker-off": ("LRU", "long-context", "BugFix", "Tool Calling"),
                "inkling-short-4k": ("BugFix", "Tool Calling"),
                "gemma-4k-docker-off": ("load-4k",), "inkling-4k-docker-off": ("load-4k",)}
    for runner in ("mlx", "gguf"):
        for setting in ("off", "f16", "q8", "q4"):
            expected[f"cache-{runner}-{setting}"] = ("cache-long", "cache-decode")
    by_key = {(row["group"], row["family"]): row for row in rows}
    matrix = []
    for group, families in expected.items():
        guard = None
        for family in families:
            row = by_key.get((group, family))
            status = row["status"] if row else "not_run_after_guard" if guard else "pending"
            matrix.append({"group": group, "family": family, "status": status, "prior_guard": guard})
            if status.endswith("_guard"):
                guard = status
    save(OUT / "summary.json", {"historical_v3": historical, "advanced_runs": rows, "docker_snapshots": snapshots,
                               "cache_profiles": cache_profiles, "matrix": matrix})
    with (OUT / "runs.csv").open("w") as stream:
        fields = list(dict.fromkeys(key for row in rows for key in row if key != "quality"))
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    for french in (True, False):
        name = "README.md" if french else "README.en.md"
        page = OUT.parent / name
        initial = page.read_text().split("<!-- auto -->", 1)[0].rstrip()
        historical_headers = (("Machine", "Total s", "Ollama s", "Chargement s", "Préremplissage s", "Décodage s",
                               "Entrée", "Cache", "Hors cache", "Sortie", "Req.", "Outils", "Hors Ollama s")
                              if french else ("Machine", "Total s", "Ollama s", "Load s", "Prefill s", "Decode s",
                                               "In", "Cached", "Uncached", "Out", "Req.", "Tools", "Outside s"))
        hist = table(historical_headers, historical,
                     ("machine", "wall_seconds", "total_duration", "load_duration", "prompt_eval_duration",
                      "eval_duration", "prompt_eval_count", "prompt_eval_cached_count", "uncached_tokens",
                      "eval_count", "requests", "tools", "outside_ollama_seconds"))
        run_headers = (("Profil", "Épreuve", "Statut", "Durée s", "Décodage t/s", "Entrée", "Sortie", "Score", "Pic GPU octets")
                       if french else ("Profile", "Test", "Status", "Wall s", "Decode t/s", "In", "Out", "Score", "GPU memory max (bytes)"))
        new = table(run_headers,
                    rows, ("group", "family", "status", "wall_seconds", "decode_tps", "prompt_eval_count",
                           "eval_count", "score", "gpu_system_memory_bytes_max"))
        docker = table(("Docker", "Free indicator %", "Docker RSS MiB", "Guest RAM bytes", "Swap"), snapshots,
                       ("state", "free_percent", "docker_rss_mib", "vm_bytes", "swap"))
        cache = table(("Profile", "Runner Flash", "K type", "Main KV buffer MiB"), cache_profiles,
                      ("profile", "runner_flash", "effective_k_types", "kv_buffer_mib"))
        page.write_text(f"{initial}\n\n<!-- auto -->\n\n{hist}\n\n{docker}\n\n{cache}\n\n{new}\n")


if __name__ == "__main__":
    main()
