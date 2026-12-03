"""Translate recorded measurements to explicit v1 units and statuses."""
from datetime import datetime, timezone
import re


def utc_timestamp():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def configuration(**values):
    return dict(schema_version=1, engine="Ollama", version=None, backend=None, context_tokens=None,
                flash_attention=None, kv_k=None, kv_v=None, load="unknown", timing="unknown") | values


def campaign(key, machine, contributor, author, day, commit, *, reference=False, **extra):
    if not isinstance(author, str) or not re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})", author):
        raise ValueError("A valid measurement author GitHub handle is required")
    return dict(schema_version=1, id=key, machine=machine, contributor=contributor, measured_by=author,
                executed_on=day, benchmark_commit=commit, protocol="v1", evidence=[], runs=[],
                provenance=dict(origin="maintainer" if reference else "community",
                                technical="pending", reproduction="not_independently_reproduced")) | extra


def execution(row):
    state = row["status"]
    if state == "guard_interrupted":
        return "thermal_guard" if "temperature" in row.get("reason", "").lower() else (
            "memory_guard" if any(word in row.get("reason", "").lower()
                                  for word in ("memory", "memavailable", "swap", "oom")) else "interrupted")
    if state == "execution_error" and any(term in row.get("reason", "").lower() for term in
                                         ("unsupported architecture", "unknown model architecture", "not supported")):
        return "unsupported"
    if row.get("outcome") == "request_error" or row.get("request_errors"):
        return "execution_error"
    if state == "completed" and row.get("length_stops") and not row.get("qualified"):
        return "generation_limit"
    return {"timed_out":"timeout", "session_interrupted":"interrupted", "started":"interrupted"}.get(state, state)


def metrics(row, *, page_bytes=None):
    names = {
        "load_duration": ("load_seconds", 1e-9), "prompt_eval_duration": ("prefill_seconds", 1e-9),
        "eval_duration": ("generation_seconds", 1e-9), "wall_seconds": ("resolution_seconds", 1),
        "prompt_eval_count": ("input_tokens", 1), "prompt_eval_cached_count": ("cached_tokens", 1),
        "eval_count": ("generated_tokens", 1), "requests": ("requests", 1), "tool_calls": ("tool_calls", 1),
        "generation_tokens_per_second": ("generation_tokens_per_second", 1),
        "decode_tps": ("generation_tokens_per_second", 1), "kv_mib": ("kv_bytes", 2**20),
        "docker_validation_seconds": ("validation_seconds", 1), "docker_run_seconds": ("validation_seconds", 1),
        "peak_system_gib": ("system_peak_bytes", 2**30), "minimum_available_gib": ("available_min_bytes", 2**30),
        "peak_swap_used_kib": ("swap_used_peak_bytes", 2**10), "swap_used_peak_gib": ("swap_used_peak_bytes", 2**30),
        "peak_memory_psi_full": ("memory_psi_full_percent", 1), "peak_memory_psi_some": ("memory_psi_some_percent", 1),
        "temperature_peak_c": ("temperature_peak_c", 1), "free_min_percent": ("free_min_percent", 1),
        "gpu_system_memory_peak_gib": ("gpu_shared_peak_bytes", 2**30), "mem_info_gtt_used": ("gpu_shared_peak_bytes", 1),
    }
    if page_bytes:
        names.update(swap_in_pages=("swap_in_bytes", page_bytes), swap_out_pages=("swap_out_bytes", page_bytes))
    result = {target: row[source] * factor for source, (target, factor) in names.items()
              if row.get(source) is not None}
    if "system_peak_bytes" in result:
        result["system_memory_definition"] = "linux_memtotal_minus_memavailable"
    if "available_min_bytes" in result:
        result["available_memory_definition"] = "linux_memavailable"
    if "gpu_shared_peak_bytes" in result:
        result["gpu_memory_definition"] = "linux_amdgpu_gtt" if "mem_info_gtt_used" in row else "macos_metal_system"
    if result.get("prefill_seconds") and "input_tokens" in result and "cached_tokens" in result:
        result["input_tokens_per_second"] = (result["input_tokens"] - result["cached_tokens"]) / result["prefill_seconds"]
    return result


def normalized_run(campaign_id, machine, artifact, benchmark, config, repetition, row, evidence, *, page_bytes=None):
    status = execution(row)
    score = None
    outcome = "not_evaluated"
    if row.get("visible") is not None and row.get("visible_total") and status != "not_run":
        score = dict(passed=row["visible"], total=row["visible_total"])
        if row.get("hidden") is not None:
            score.update(hidden_passed=row["hidden"], hidden_total=row["hidden_total"])
        outcome = ("passed" if row.get("qualified") and status == "completed" else
                   "partially_passed" if score["passed"] + score.get("hidden_passed", 0) else "failed")
    duration = row.get("wall_seconds", row.get("seconds"))
    return dict(schema_version=1, id=f"{campaign_id}-{row['id']}", contribution=campaign_id,
                machine=machine, model=artifact["model"], artifact=artifact["id"],
                benchmark=benchmark, configuration=config, repetition=repetition,
                started_at=row.get("started_at"), duration_seconds=duration, execution=status,
                functional=outcome, score=score, provenance="campaign", evidence=evidence,
                metrics=metrics(row, page_bytes=page_bytes),
                **({"stop_reason": row["stop_reason"]} if row.get("stop_reason") else {}),
                **({"source_record": row["source_record"]} if row.get("source_record") else {}))
