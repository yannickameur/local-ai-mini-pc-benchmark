"""Export anonymized BMAX runs and derive scores from the archived evidence."""
import argparse
import json
from pathlib import Path
import re
from statistics import median
import subprocess

from campaign_macos import ROOT, save

OUT = ROOT / "machines/bmax-b8a-pro/final"
EVIDENCE = re.compile(
    r"flash_attn\s*=|llama_kv_cache:.*(?:K \(|KV buffer size)|offloaded .* layers to GPU|"
    r"Vulkan0 .*buffer size|n_ctx\s*=|warmup: flash attention|general\.architecture|loading model tensors|library=Vulkan|"
    r"level=(?:WARN|ERROR).*?(?:cache|flash|memory|runner|Vulkan)", re.I
)
PRIVATE = re.compile(r"/(?:home|Users)/[^\s'\"]+|(?:192\.168|172\.(?:1[6-9]|2\d|3[01])|10\.\d+)\.\d+\.\d+")
SAFE_ID = re.compile(r"[a-z0-9_-]+")


def cleaned(text):
    hostname = subprocess.check_output(["hostname"], text=True).strip()
    if hostname.lower() != "bmax":
        text = re.sub(rf"\b{re.escape(hostname)}\b", "BMAX", text, flags=re.I)
    return PRIVATE.sub(lambda match: "/redacted" if match[0].startswith("/") else "<local>", text)


def log_metrics(text):
    flash = list(re.finditer(r"llama_context: flash_attn\s*=\s*(\w+)", text))
    actual = text[flash[-1].end():] if flash else text
    caches = re.findall(r"llama_kv_cache: size =\s*([\d.]+) MiB .*?K \(([^)]+)\).*?V \(([^)]+)\)", actual)
    layers = re.findall(r"offloaded (\d+)/(\d+) layers to GPU", text)
    return dict(flash=flash[-1][1] if flash else None,
                kv_mib=sum(float(cache[0]) for cache in caches) if caches else None,
                k_type="+".join(sorted({cache[1] for cache in caches})) or None,
                v_type="+".join(sorted({cache[2] for cache in caches})) or None,
                kv_allocations_mib=[float(cache[0]) for cache in caches],
                offloaded_layers=layers[-1] if layers else None)



def counts(block, expected):
    output = block.get("output", "")
    ran = re.search(r"Ran (\d+) tests?", output)
    if not ran or int(ran[1]) != expected or block.get("returncode") not in {0, 1}:
        return None
    return sum(line.endswith(" ... ok") for line in output.splitlines())


def response_parts(response):
    message = response.get("message", response)
    content = (message.get("content", message.get("response")) or "").strip()
    thinking = (message.get("thinking") or "").strip()
    blocks = re.findall(r"<think>.*?(?:</think>|$)", content, flags=re.DOTALL | re.IGNORECASE)
    final_text = re.sub(r"<think>.*?(?:</think>|$)", "", content, flags=re.DOTALL | re.IGNORECASE).strip()
    return bool(thinking or blocks), final_text


def request_metrics(responses):
    result = {}
    for key in ("load_duration", "prompt_eval_duration", "eval_duration",
                "prompt_eval_count", "prompt_eval_cached_count", "eval_count"):
        values = [r[key] for r in responses if key in r]
        if values:
            result[key] = sum(values)
    result["responses"] = len(responses)
    result["length_stops"] = sum(r.get("done_reason") == "length" for r in responses)
    parts = [response_parts(response) for response in responses]
    result["thinking_responses"] = sum(thinking for thinking, _ in parts)
    result["final_text_responses"] = sum(bool(content) for _, content in parts)
    if result.get("eval_duration"):
        result["generation_tokens_per_second"] = result["eval_count"] / (result["eval_duration"] / 1e9)
    return result


def summarize(directory, record, evidence):
    row = dict(record, **log_metrics(evidence))
    memory = directory / "memory.jsonl"
    if memory.exists() and memory.stat().st_size:
        samples = [json.loads(line) for line in memory.read_text().splitlines()]
        row.update(peak_system_gib=max(s["used_kib"] for s in samples) / 1024**2,
                   minimum_available_gib=min(s["available_kib"] for s in samples) / 1024**2,
                   peak_memory_psi_some=max(s["psi"]["some"] for s in samples),
                   peak_memory_psi_full=max(s["psi"]["full"] for s in samples),
                   swap_out_pages=samples[-1]["swap_out_pages"] - samples[0]["swap_out_pages"],
                   peak_swap_used_kib=max(s["swap_used_kib"] for s in samples))
        temperatures = [v for s in samples for v in s["temperature_millic"].values() if v is not None]
        if temperatures:
            row["temperature_peak_c"] = max(temperatures) / 1000
        for key in ("mem_info_gtt_used", "mem_info_vram_used"):
            values = [s["gpu_bytes"][key] for s in samples if s["gpu_bytes"].get(key) is not None]
            if values:
                row[key] = max(values)
        if "swap_in_pages" in samples[0]:
            row["swap_in_pages"] = samples[-1]["swap_in_pages"] - samples[0]["swap_in_pages"]
    reports = list(directory.glob("*-agentic*.json"))
    tools = list(directory.glob("*-toolcalling.json"))
    response = directory / "response.json"
    result = directory / "result.json"
    family = row["family"]
    if reports:
        report = json.loads(reports[0].read_text())
        expected = 5 if family == "Agentic V1" else 20
        final = report["final_tests"]
        visible = final.get("passed") if final.get("count") == expected else counts(final, expected)
        trace = report["trace"]
        executions = [call for step in trace for call in step.get("executions", [])]
        path_calls = [call for call in executions if call["tool"] in {"read_file", "write_file"}]
        row.update(wall_seconds=report["duration"], visible=visible, visible_total=expected,
                   request_errors=sum("error" in step for step in trace),
                   tool_calls=len(executions),
                   absolute_path_calls=sum(str(call["arguments"].get("path", "")).startswith("/") for call in path_calls
                                           if isinstance(call.get("arguments"), dict)),
                   rejected_tool_calls=sum(isinstance(call["output"], dict) and "error" in call["output"]
                                           for call in executions),
                   requests=len(trace), stop_reason=report.get("stop_reason"),
                   agent_verified=report.get("agent_verified"))
        responses = [step["response"] for step in trace if "response" in step]
        row.update(request_metrics(responses))
        if visible is not None:
            row.update(qualified=visible == expected and report["tests_unchanged"]
                       and report.get("agent_verified", True))
        if family == "Agentic V3":
            independent = directory / "independent-validation.json"
            proof = json.loads(independent.read_text()) if independent.exists() else {}
            row["hidden"] = report["hidden_tests"]["passed"] if report["hidden_tests"]["count"] == 10 else None
            row["hidden_total"] = 10
            row["qualified"] = (report["qualified"] and proof.get("public_function_signatures_match", False)
                                and proof.get("test_fixtures_unchanged", False)
                                and counts(proof["visible"], 20) == 20 and counts(proof["hidden"], 10) == 10)
            timing = directory / "timings.json"
            if timing.exists():
                row["docker_validation_seconds"] = sum(event["seconds"] for event in json.loads(timing.read_text())
                                                       if event["kind"] == "docker_run")
    elif tools:
        cases = json.loads(tools[0].read_text())
        row.update(visible=sum(case["passed"] for case in cases), visible_total=len(cases),
                   qualified=all(case["passed"] for case in cases), requests=len(cases))
        row.update(request_metrics([case["result"] for case in cases if "result" in case]))
        row["tool_calls"] = sum(len(case.get("result", {}).get("message", {}).get("tool_calls", []))
                                for case in cases)
        row["request_errors"] = sum("error" in case for case in cases)
    elif response.exists():
        body = json.loads(response.read_text())
        row.update(request_metrics([body]))
        _, content = response_parts(body)
        quality = json.loads(result.read_text()).get("quality", {}) if result.exists() else {}
        if family == "BugFix":
            row.update(suite="common-8", visible=counts(quality.get("reference_tests", {}), 8), visible_total=8)
        elif family == "LRU":
            row["qualified"] = bool(content and quality.get("unfenced") and quality.get("within_100_lines")
                                    and quality.get("independent_tests", {}).get("returncode") == 0)
        elif family == "long-context":
            row.update(visible=len(quality.get("detected") or []), visible_total=3,
                       qualified=quality.get("strict_json") and not quality.get("missed")
                       and quality.get("false_positives") == 0)
        if family != "memory" and not content:
            row.update(output="no_final_text", qualified=False)
        elif quality.get("syntax_valid") is False:
            row.update(output="invalid_python", qualified=False)
        elif family == "BugFix":
            row["qualified"] = row["visible"] == 8
    if row["family"] == "memory" and result.exists():
        resident = json.loads(result.read_text())["models"]
        if resident:
            row["resident_context"] = resident[0].get("context_length")
            row["resident_vram_bytes"] = resident[0].get("size_vram")
    if row["status"] != "completed":
        row["outcome"] = row["status"]
    elif row.get("request_errors"):
        row["outcome"] = "request_error"
    elif family == "memory":
        row["outcome"] = "loaded"
    elif "output" in row:
        row["outcome"] = row["output"]
    elif row.get("qualified"):
        row["outcome"] = "passed"
    elif row.get("length_stops"):
        row["outcome"] = "generation_limit"
    else:
        row["outcome"] = "failed"
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runs", type=Path)
    args = parser.parse_args()
    rows = []
    for expected in json.loads((OUT / "plan.json").read_text()):
        key = expected["id"]
        assert SAFE_ID.fullmatch(key)
        source = args.runs / key
        path = source / "run.json"
        record = json.loads(path.read_text()) if path.exists() else dict(expected, status="not_run")
        if record["status"] in {"not_run", "started"}:
            rows.append(dict(record, status="not_run", outcome="not_run"))
            continue
        target = OUT / "runs" / key
        target.mkdir(parents=True, exist_ok=True)
        for file in source.iterdir():
            if file.suffix in {".json", ".jsonl", ".ndjson"}:
                (target / file.name).write_text(cleaned(file.read_text()))
        log = source / "runner.log"
        evidence = "\n".join(line for line in log.read_text(errors="replace").splitlines() if EVIDENCE.search(line)) if log.exists() else ""
        (target / "runner-evidence.log").write_text(cleaned(evidence) + "\n")
        rows.append(summarize(target, json.loads((target / "run.json").read_text()), evidence))
    by_id = {row["id"]: row for row in rows}
    for row in rows:
        if row["status"] == "not_run" and row.get("requires"):
            parent = by_id[row["requires"]]
            if parent["status"] != "completed":
                row["blocked_by"] = parent["id"]
    profiles = {}
    selected = {}
    for model, caches in (("qwen", ("f16", "q8_0", "q4_0")), ("gemma", ("q8_0", "q4_0"))):
        groups = []
        for cache in caches:
            trials = [row for row in rows if row["id"].startswith(model + "-") and row["cache"] == cache
                      and row["family"] == "Agentic V3" and row.get("qualified")
                      and row["status"] == "completed" and row["flash"] == "enabled"
                      and row["k_type"] == cache == row["v_type"]]
            durations = [row["wall_seconds"] for row in trials]
            group = dict(cache=cache, qualified_repetitions=len(trials), durations_seconds=durations)
            if len(trials) >= 2:
                group.update(median_seconds=median(durations), range_seconds=[min(durations), max(durations)])
            if trials:
                group["kv_mib"] = trials[0]["kv_mib"]
                group["peak_system_gib"] = max(row["peak_system_gib"] for row in trials)
            groups.append(group)
        profiles[model] = groups
        eligible = [group for group in groups if group["qualified_repetitions"] == 3]
        if eligible:
            fastest = min(group["median_seconds"] for group in eligible)
            selected[model] = min((group for group in eligible if group["median_seconds"] <= 1.05 * fastest),
                                  key=lambda group: (group["kv_mib"], group["median_seconds"]))["cache"]
    save(OUT / "summary.json", dict(**profiles, selected=selected, runs=rows))



if __name__ == "__main__":
    main()
