"""Qualify historical models in ascending disk size and capture sustained performance."""
import argparse
import fcntl
import json
import subprocess
import subprocess

from campaign_macos import ROOT, save
from profile_apple_silicon import APP, PROFILE, PROFILES, STATE, QualificationGuard, clean_log, measure, query, start_server, unload
from run_macos_campaign import GIB, bounded, conditions

MODELS = [
    "lfm3:1.7b", "qwen3.5:4b", "lfm2.5:8b", "lfm2.5:24b", "devstral-small-2:24b",
    "gemma4:26b-a4b", "muse-glimmer:30b", "hf.co/axteam/Nanbeige4.3-33B-GGUF:Q4_K_M",
]


def run_model(model, info, budget):
    if model["size"] <= 0 or info.get("remote_host") or info.get("remote_model"):
        return "no_local_weights", []
    if model["size"] > budget:
        return "deferred_for_metal_headroom", []
    results = []
    for context in (4096, 8192, 16384, 32768):
        try:
            result = measure(PROFILE, model, "apple-load", "single-model", 1, "unloaded", context, deadline=120)
        except QualificationGuard as error:
            if str(error) != "memory_pressure_guard":
                raise
            result = {"status": "failed", "reason": str(error)}
        results.append({"context": context, "status": result["status"], "reason": result.get("reason")})
        if result.get("reason") == "memory_pressure_guard":
            return "memory_pressure_guard_observed", results
        if result["status"] != "completed":
            return "load_or_inference_failed", results
    return "qualified", results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--thermal-only", action="store_true")
    parser.add_argument("--continuous-thermal", action="store_true")
    args = parser.parse_args()
    state_path = STATE / "model-qualification.json"
    previous = json.loads(state_path.read_text()) if state_path.exists() else {}
    metal = json.loads((STATE / "initial.json").read_text())["metal"]
    budget = min(15 * GIB, metal["recommended_max_working_set_bytes"] - 3 * GIB)
    with (ROOT / ".git/macos-campaign.lock").open("w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        for tag in query(APP, "ps")["models"]:
            if tag["name"] != "qwen3.5:4b":
                raise RuntimeError("The existing server has an unrelated loaded model")
            unload(APP, tag["name"])
        server, log = start_server("qualification", PROFILES["single-model"])
        try:
            qwen = next(tag for tag in query(PROFILE, "tags")["models"] if tag["name"] == "qwen3.5:4b")
            for repetition in range(1, 4):
                measure(PROFILE, qwen, "apple-lru-no-thinking", "single-model", repetition,
                        "unloaded" if repetition == 1 else "warm", 4096, deadline=120)
            unload(PROFILE, qwen["name"])
            variant = "single-model-awake" if args.continuous_thermal else "single-model"
            thermal_path = STATE / ("sustained-thermal-awake.json" if args.continuous_thermal else "sustained-thermal.json")
            thermal = json.loads(thermal_path.read_text()) if thermal_path.exists() else {}
            probe = ["swift", str(ROOT / "scripts/fixtures/metal_memory.swift")]
            if "before" not in thermal:
                thermal["before"] = json.loads(subprocess.check_output(probe, text=True, timeout=60))
                save(thermal_path, thermal)
            for repetition in range(1, 7):
                if query(APP, "ps")["models"]:
                    raise RuntimeError("An existing-server inference workload is active")
                measure(PROFILE, qwen, "apple-sustained", variant, repetition,
                        "unloaded" if repetition == 1 else "warm", 4096, deadline=120)
            unload(PROFILE, qwen["name"])
            thermal["after"] = json.loads(subprocess.check_output(probe, text=True, timeout=60))
            save(thermal_path, thermal)
            if args.thermal_only:
                return
            for index, name in enumerate(MODELS):
                if previous.get(name, {}).get("status") in {"qualified", "deferred_for_metal_headroom", "load_or_inference_failed", "no_local_weights", "download_unavailable", "memory_pressure_guard_observed"}:
                    continue
                issue = conditions()
                if issue:
                    raise RuntimeError(issue)
                if query(APP, "ps")["models"]:
                    raise RuntimeError("An existing-server inference workload is active")
                tags = {tag["name"]: tag for tag in query(PROFILE, "tags")["models"]}
                if name not in tags:
                    scratch = ROOT / ".git" / f"apple-pull-{index}.log"
                    # Ollama pulls model artifacts through the temporary local daemon.
                    pulled = bounded(["env", f"OLLAMA_HOST=127.0.0.1:{PROFILE}", "ollama", "pull", name],
                                     1800, scratch)
                    tags = {tag["name"]: tag for tag in query(PROFILE, "tags")["models"]}
                    if name not in tags:
                        lines = scratch.read_text(errors="replace").splitlines()
                        errors = [line.strip() for line in lines if line.startswith("Error:")]
                        error = errors[-1] if errors else pulled
                        previous[name] = {"status": "download_unavailable", "reason": error[:300]}
                        save(state_path, previous)
                        continue
                tag = tags[name]
                info = query(PROFILE, "show", {"model": name})
                status, contexts = run_model(tag, info, budget)
                previous[name] = {"status": status, "contexts": contexts, "digest": tag["digest"],
                                  "size_bytes": tag["size"], "details": tag["details"],
                                  "architecture_info": info.get("model_info"), "weight_guard_bytes": budget}
                save(state_path, previous)
                unload(PROFILE, name)
        finally:
            server.terminate()
            server.wait(timeout=20)
            clean_log(log, STATE / "model-qualification.log")


if __name__ == "__main__":
    main()
