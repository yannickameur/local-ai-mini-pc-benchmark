"""Plan and resume the macOS matrix, with bounded local runs and safety checks."""
import argparse
import csv
import fcntl
import json
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import sys
import time

from campaign_macos import DATA, DEADLINES, MACHINE, PORT, ROOT, api, save

GIB = 1024 ** 3
RESULTS = MACHINE / "results"
STATE = RESULTS / "campaign-state.json"


def text(*command):
    return subprocess.check_output(command, text=True, timeout=10)


def conditions():
    free = re.search(r"free percentage: (\d+)%", text("memory_pressure", "-Q"))
    therm = text("pmset", "-g", "therm")
    cap = re.search(r"CPU_Speed_Limit\s*=\s*(\d+)", therm)
    if free is None or int(free[1]) < 15:
        return "memory_pressure_guard"
    if cap and int(cap[1]) < 100:
        return "thermal_guard"
    if shutil.disk_usage(ROOT).free < 30 * GIB:
        return "disk_reserve_guard"
    return None


def bounded(command, deadline, log, extra_guard=None):
    with log.open("w") as output:
        child = subprocess.Popen(command, stdout=output, stderr=subprocess.STDOUT,
                                 start_new_session=True)
        started = time.monotonic()
        try:
            while child.poll() is None:
                issue = conditions() or (extra_guard() if extra_guard else None)
                if issue:
                    return issue
                if time.monotonic() - started > deadline:
                    return "deadline"
                time.sleep(2)
            return "finished" if child.returncode == 0 else "process_failed"
        finally:
            if child.poll() is None:
                os.killpg(child.pid, signal.SIGTERM)
                try:
                    child.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    os.killpg(child.pid, signal.SIGKILL)
                    child.wait()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--historical-only", action="store_true")
    parser.add_argument("--plan-only", action="store_true")
    parser.add_argument("--retry-failures", action="store_true")
    parser.add_argument("--family", choices=DEADLINES, action="append")
    parser.add_argument("--exclusive-existing-server", action="store_true")
    args = parser.parse_args()

    def external_guard():
        if args.exclusive_existing_server:
            original = json.loads(text("curl", "--max-time", "3", "-fs", "http://127.0.0.1:11434/api/ps"))
            if original["models"]:
                return "external_inference_guard"
        return None
    with (MACHINE / "historical-matrix.csv").open() as source:
        matrix = list(csv.DictReader(source))
    log_dir = RESULTS / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    state = json.loads(STATE.read_text()) if STATE.exists() else {"models": {}, "jobs": {}}
    qualification_path = RESULTS / "apple-silicon/model-qualification.json"
    qualification = json.loads(qualification_path.read_text()) if qualification_path.exists() else {}
    unsafe = {json.loads(path.read_text())["model"] for path in DATA.glob("*/run.json")
              if json.loads(path.read_text()).get("reason") == "memory_pressure_guard"}
    with (ROOT / ".git/macos-campaign.lock").open("w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        for row in matrix:
            model = row["model"]
            for family in DEADLINES:
                job = state["jobs"].setdefault(model + " / " + family, {
                    "historical": bool(row[family]), "status": "not_run",
                    "repetitions": 3 if family in {"LRU", "long-context", "Agentic V3"} else 1})
                job.setdefault("reason", "planned")
        save(STATE, state)
        if args.plan_only:
            return

        selected_profile = os.environ.get("BENCH_PROFILE", "existing")
        for historical in (True, False):
            if not historical and args.historical_only:
                break
            for index, row in enumerate(matrix):
                model = row["model"]
                execution_order = ("long-context", "BugFix", "Tool Calling", "Agentic V1",
                                   "Agentic V2", "Agentic V3", "LRU")
                for family in execution_order:
                    job = state["jobs"][model + " / " + family]
                    if args.family and family not in args.family:
                        continue
                    if job["historical"] != historical or (
                        job["status"] == "completed" and job.get("profile", "existing") == selected_profile
                    ):
                        continue
                    if not args.retry_failures and job["status"] == "failed":
                        continue
                    issue = conditions() or external_guard()
                    if issue:
                        job.update(status="interrupted", reason=issue)
                        save(STATE, state)
                        return
                    for resident in api("ps")["models"]:
                        if resident["name"] not in state["models"] and resident["name"] != model:
                            job.update(status="interrupted", reason="unrelated_resident_model")
                            save(STATE, state)
                            return
                        api("generate", {"model": resident["name"], "keep_alive": 0})
                    available = {item["name"]: item for item in api("tags")["models"]}
                    if model not in available:
                        if state["models"].get(model, {}).get("status") != "download_failed":
                            log = log_dir / f"pull-{index}-{time.time_ns()}.log"
                            status = bounded(["env", f"OLLAMA_HOST=127.0.0.1:{PORT}", "ollama", "pull", model], 2700, log)
                            state["models"][model] = {"status": "downloaded" if status == "finished" else
                                                      "download_failed", "reason": status, "log": log.name}
                        available = {item["name"]: item for item in api("tags")["models"]}
                    item = available.get(model)
                    if model in unsafe:
                        job.update(status="not_run", reason="memory_pressure_guard_observed_at_qualification")
                    elif item is None:
                        job.update(status="not_run", reason="model_download_unavailable")
                    elif item["size"] > qualification.get(model, {}).get("weight_guard_bytes", 15 * GIB):
                        state["models"].setdefault(model, {"status": "preexisting"}).update(
                            digest=item["digest"], size_bytes=item["size"], details=item["details"])
                        job.update(status="not_run", reason="conservative_weight_cap")
                    else:
                        show = api("show", {"model": model, "verbose": False})
                        if show.get("remote_model") or show.get("remote_host") or not item["size"]:
                            job.update(status="not_run", reason="remote_or_no_local_weights")
                            save(STATE, state)
                            continue
                        entry = state["models"].setdefault(model, {"status": "preexisting"})
                        entry.update(digest=item["digest"], size_bytes=item["size"],
                                     details=item["details"], model_info=show.get("model_info", {}))
                        save(STATE, state)
                        log = log_dir / f"run-{index}-{time.time_ns()}.log"
                        repetitions = job["repetitions"]
                        status = bounded([sys.executable, str(ROOT / "scripts/campaign_macos.py"),
                                          "--family", family, "--model", model, "--repeat", str(repetitions)],
                                         repetitions * (DEADLINES[family] + 90), log, external_guard)
                        count = sum(record["model"] == model and record["family"] == family
                                    and record["status"] == "completed"
                                    and record.get("profile", "existing") == selected_profile
                                    and record["digest"] == item["digest"]
                                    for record in (json.loads(path.read_text()) for path in DATA.glob("*/run.json")))
                        job.update(status="completed" if count >= repetitions else
                                   ("failed" if status in {"finished", "process_failed"} else "interrupted"),
                                   reason=status, completed_repetitions=count, log=log.name,
                                   profile=selected_profile)
                        if status.endswith("_guard"):
                            api("generate", {"model": model, "keep_alive": 0})
                            save(STATE, state)
                            return
                    save(STATE, state)


if __name__ == "__main__":
    main()
