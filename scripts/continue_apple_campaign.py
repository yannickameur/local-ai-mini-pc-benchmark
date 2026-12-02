"""Run qualification, select a verified local profile, and launch the general campaign."""
import argparse
import json
import os
import re
import subprocess
import sys

from campaign_macos import ROOT, save
from profile_apple_silicon import APP, PROFILE, PROFILES, RUNS, STATE, clean_log, query, start_server, unload


def execute(script, *args, env=None):
    subprocess.run([sys.executable, str(ROOT / "scripts" / script), *args], env=env, check=True)


def choose():
    key = "single-model"
    evidence = (STATE / f"{key}.log").read_text()
    if not re.search(r"request scheduler.*\bparallel=1\b", evidence):
        return {"status": "unverified", "reason": "effective single-request scheduler was not observed"}
    viable = []
    for path in RUNS.glob("*/run.json"):
        run = json.loads(path.read_text())
        if run.get("family") == "apple-profile-short" and run.get("profile") == key and (
            run["status"] == "completed" and run.get("quality", {}).get("exact_expected_output")
        ):
            viable.append(path.parent.name)
    if not viable:
        return {"status": "unverified", "reason": "no successful short quality check under profile"}
    return {"status": "selected", "name": key, "environment": PROFILES[key], "evidence_runs": sorted(viable),
            "reason": "verified single-request scheduler and successful deterministic control",
            "jarvis_equivalent": False,
            "jarvis_equivalence_limit": "runtime effect of Flash Attention and quantized KV cache not established"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--historical-only", action="store_true")
    parser.add_argument("--profiles-already-run", action="store_true")
    parser.add_argument("--continuous-thermal", action="store_true")
    parser.add_argument("--campaign-only", action="store_true")
    parser.add_argument("--retry-failures", action="store_true")
    parser.add_argument("--family", action="append", default=[])
    args = parser.parse_args()
    if args.campaign_only:
        profile = json.loads((STATE / "selected-profile.json").read_text())
    else:
        extra = ["--profiles-only"] if args.profiles_already_run else []
        execute("profile_apple_silicon.py", "--long-context", *extra)
        execute("qualify_apple_models.py", *(["--continuous-thermal"] if args.continuous_thermal else []))
        profile = choose()
        save(STATE / "selected-profile.json", profile)
    if profile["status"] != "selected":
        raise RuntimeError(profile["reason"])
    if query(APP, "ps")["models"]:
        raise RuntimeError("The initial Ollama server has an active model")
    server, log = start_server("general-campaign", PROFILES[profile["name"]])
    try:
        extra = ["--historical-only"] if args.historical_only else []
        extra.append("--exclusive-existing-server")
        if args.retry_failures:
            extra.append("--retry-failures")
        for family in args.family:
            extra.extend(("--family", family))
        execute("run_macos_campaign.py", *extra,
                env=dict(os.environ, BENCH_OLLAMA_PORT=str(PROFILE), BENCH_PROFILE=profile["name"]))
    finally:
        server.terminate()
        server.wait(timeout=20)
        clean_log(log, STATE / "general-campaign.log")
        execute("summarize_macos.py")


if __name__ == "__main__":
    main()
