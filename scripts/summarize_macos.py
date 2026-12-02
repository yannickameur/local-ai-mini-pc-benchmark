"""Recompute tabular measurements from individual macOS runs."""
import csv
import json
from pathlib import Path
import re
from statistics import median

from score_macos import score_context

MACHINE = Path(__file__).resolve().parents[1] / "machines/macbook-air-m2-24gb"
RESULTS = MACHINE / "results"


def ratio(count, duration):
    return count * 1e9 / duration if count is not None and duration else None


def memory_series(path):
    if not path.exists():
        return []
    series = []
    for line in path.read_text().splitlines():
        if re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", line):
            series.append({"timestamp": line})
        if not series:
            continue
        page = re.search(r"page size of (\d+) bytes", line)
        if page:
            series[-1]["page_bytes"] = int(page[1])
        pressure = re.search(r"memory free percentage: (\d+)%", line)
        if pressure:
            series[-1]["free_indicator_percent"] = int(pressure[1])
        gpu = re.match(r'"(Device Utilization %|In use system memory)"=(\d+)', line)
        if gpu:
            key = "gpu_utilization_percent" if gpu[1] == "Device Utilization %" else "gpu_system_memory_bytes"
            series[-1][key] = int(gpu[2])
        counters = re.match(r"(Pages occupied by compressor|Swapins|Swapouts):\s*(\d+)", line)
        if counters:
            series[-1][counters[1]] = int(counters[2])
        memory_counts = re.match(r"(Anonymous pages|Pages wired down|Pages free):\s*(\d+)", line)
        if memory_counts and series[-1].get("page_bytes"):
            key = {"Anonymous pages": "anonymous_bytes", "Pages wired down": "wired_bytes",
                   "Pages free": "strictly_free_bytes"}[memory_counts[1]]
            series[-1][key] = int(memory_counts[2]) * series[-1]["page_bytes"]
        process = re.fullmatch(r"(?:ollama_process: )?(\d+) (\d+(?:\.\d+)?)", line)
        if process:
            series[-1]["ollama_rss_sum_bytes"] = series[-1].get("ollama_rss_sum_bytes", 0) + int(process[1]) * 1024
            series[-1]["ollama_cpu_percent_sum"] = series[-1].get("ollama_cpu_percent_sum", 0.0) + float(process[2])
        swap = re.search(r"used = (\d+(?:\.\d+)?)([KMG])", line)
        if line.startswith("vm.swapusage:") and swap:
            series[-1]["swap_used_bytes"] = float(swap[1]) * (1024 ** ("KMG".index(swap[2]) + 1))
    return series


def agent_scores(directory, report, row):
    parsed = json.loads((directory / report).read_text())
    if isinstance(parsed, list):
        row.update(passed=sum(case["passed"] for case in parsed), total=len(parsed))
        return
    final = parsed["final_tests"]
    row.update(agent_wall_seconds=parsed["duration"], passed=final.get("passed"),
               total=final.get("count"), stop_reason=parsed.get("stop_reason"),
               tests_unchanged=parsed.get("tests_unchanged"),
               requests=parsed["steps"], agent_verified=parsed.get("agent_verified"),
               tool_calls=sum(len(step.get("executions", [])) for step in parsed["trace"]))
    if row["passed"] is None:
        row["passed"] = sum(line.endswith(" ... ok") for line in final["output"].splitlines())
        count = re.search(r"Ran (\d+) tests?", final["output"])
        row["total"] = int(count[1]) if count else None
    if "hidden_tests" in parsed:
        row.update(hidden_passed=parsed["hidden_tests"]["passed"], hidden_total=parsed["hidden_tests"]["count"])


def write_csv(path, rows):
    fields = list(dict.fromkeys(key for row in rows for key in row))
    with path.open("w") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        if fields:
            writer.writeheader()
            writer.writerows(rows)


def main():
    rows, memory = [], []
    for path in sorted((RESULTS / "data").glob("*/run.json")):
        record = json.loads(path.read_text())
        row = {key: record.get(key) for key in ("model", "family", "context", "profile", "repetition", "phase_requested",
                                                  "digest", "historical", "status", "reason", "failure_type", "wall_seconds")}
        row["run_id"] = path.parent.name
        stream = path.parent / "response.ndjson"
        if stream.exists():
            chunks = []
            for line in stream.read_text().splitlines():
                try:
                    chunks.append(json.loads(line))
                except ValueError:
                    continue
            row["thinking_stream_events"] = sum(bool(chunk.get("thinking")) for chunk in chunks)
            row["answer_stream_events"] = sum(bool(chunk.get("response")) for chunk in chunks)
        row["profile"] = row["profile"] or "existing"
        resident = next((model for model in record.get("resident", []) if model.get("name") == row["model"]), {})
        row["effective_context"] = resident.get("context_length")
        row["ollama_resident_bytes"] = resident.get("size")
        row["ollama_gpu_resident_bytes"] = resident.get("size_vram")
        if resident.get("size") and resident.get("size_vram") is not None:
            row["gpu_residency_percent"] = 100 * resident["size_vram"] / resident["size"]
        row["quality_exact_output"] = record.get("quality", {}).get("exact_expected_output")
        row["link"] = str(path.relative_to(RESULTS))
        metrics = record.get("metrics", {})
        row.update(metrics)
        row["generation_tps"] = ratio(metrics.get("eval_count"), metrics.get("eval_duration"))
        prompt_count = metrics.get("prompt_eval_count")
        cached = metrics.get("prompt_eval_cached_count")
        row["uncached_input_tokens"] = prompt_count - cached if prompt_count is not None and cached is not None else None
        row["ingestion_tps"] = ratio(row["uncached_input_tokens"], metrics.get("prompt_eval_duration"))
        if record.get("report"):
            agent_scores(path.parent, record["report"], row)
        quality = record.get("quality", {})
        response = path.parent / "response.json"
        if row["family"] in {"long-context", "apple-context-long"} and response.exists():
            quality = score_context(json.loads(response.read_text()).get("response", ""))
            row["strict_json"] = quality["strict_json"]
        if quality.get("parsed_schema"):
            row.update(passed=len(quality["detected"]), total=3, false_positives=quality["false_positives"],
                       explicit_incorrect_expressions=len(quality["explicit_incorrect_expressions"]))
        for field in ("unfenced", "syntax_valid", "lines", "within_100_lines", "strict_json"):
            if field in quality:
                row[field] = quality[field]
        independent = quality.get("independent_tests", {}).get("output")
        if independent is not None:
            discovery = re.search(r"Ran (\d+) tests?", independent)
            row["independent_test_total"] = int(discovery[1]) if discovery else None
            row["independent_test_passed"] = sum(line.endswith(" ... ok") for line in independent.splitlines())
        for test_kind in ("model_tests", "reference_tests"):
            if test_kind in quality:
                log = quality[test_kind]["output"]
                count = re.search(r"Ran (\d+) tests?", log)
                row.update(test_kind=test_kind, passed=sum(line.endswith(" ... ok") for line in log.splitlines()),
                           total=int(count[1]) if count else None)
        if row["status"] == "completed":
            if row["family"] == "Agentic V3":
                row["functional_result"] = ("passed" if row.get("passed") == 20 and row.get("hidden_passed") == 10
                                            and row.get("agent_verified") and row.get("tests_unchanged") else "failed")
            elif row["family"] in {"long-context", "apple-context-long"}:
                row["functional_result"] = ("passed" if row.get("passed") == 3 and row.get("strict_json")
                                            and row.get("false_positives") == 0
                                            and row.get("explicit_incorrect_expressions") == 3 else "failed")
            elif row["family"] in {"LRU", "apple-lru-no-thinking", "apple-baseline-lru"} and quality:
                row["functional_result"] = ("passed" if quality.get("unfenced") and quality.get("within_100_lines")
                                            and row.get("passed") == row.get("total") == 5
                                            and row.get("independent_test_passed") == 4 else "failed")
            elif row.get("total"):
                row["functional_result"] = "passed" if row["passed"] == row["total"] else "failed"
            elif row["quality_exact_output"] is not None:
                row["functional_result"] = "passed" if row["quality_exact_output"] else "failed"
        samples = memory_series(path.parent / "memory.log")
        row["memory_samples"] = len(samples)
        for key in ("free_indicator_percent", "swap_used_bytes", "gpu_utilization_percent", "gpu_system_memory_bytes",
                    "ollama_rss_sum_bytes", "ollama_cpu_percent_sum"):
            observed = [sample[key] for sample in samples if key in sample]
            if observed:
                row[f"{key}_min"] = min(observed)
                row[f"{key}_max"] = max(observed)
        for key in ("Swapins", "Swapouts"):
            observed = [(sample[key], sample.get("page_bytes")) for sample in samples if key in sample]
            if observed and observed[-1][1]:
                row[key.lower() + "_delta_bytes"] = (observed[-1][0] - observed[0][0]) * observed[-1][1]
        for i, sample in enumerate(samples):
            memory.append(dict(sample, sample=i, run_id=row["run_id"]))
        rows.append(row)
    write_csv(RESULTS / "runs.csv", rows)
    write_csv(RESULTS / "memory.csv", memory)
    groups = {}
    for row in rows:
        key = tuple(row[k] for k in ("model", "family", "context", "digest", "phase_requested", "profile"))
        group = groups.setdefault(key, [])
        group.append(row)
    aggregate = []
    for key, group in sorted(groups.items(), key=lambda item: tuple(str(value) for value in item[0])):
        entry = dict(zip(("model", "family", "context", "digest", "phase_requested", "profile"), key))
        for metric in ("generation_tps", "ingestion_tps", "wall_seconds", "agent_wall_seconds"):
            values = [row[metric] for row in group if row["status"] == "completed" and row.get(metric) is not None]
            if values:
                entry[metric] = {"n": len(values), "min": min(values), "median": median(values), "max": max(values)}
        aggregate.append(entry)
    (RESULTS / "summary.json").write_text(json.dumps({"runs": rows, "groups": aggregate}, indent=2) + "\n")


if __name__ == "__main__":
    main()
