"""Run BMAX attempts on a private Vulkan runner and checkpoint each result."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import time
from urllib.error import HTTPError
from urllib.request import urlopen

os.environ["BENCH_OLLAMA_PORT"] = "21434"
from campaign_macos import DEADLINES, ROOT, URL, api, run, save
from validate_agentic_v3 import validate
from report_bmax import log_metrics


def read_number(path):
    try:
        return int(path.read_text())
    except (OSError, ValueError):
        return None


def sample():
    mem = {key: int(value.split()[0]) for key, value in
           (line.split(":", 1) for line in Path("/proc/meminfo").read_text().splitlines())}
    vm = dict(line.split() for line in Path("/proc/vmstat").read_text().splitlines())
    psi = dict(re.findall(r"(?m)^(some|full) avg10=([0-9.]+)", Path("/proc/pressure/memory").read_text()))
    sensors = {}
    for path in sorted(Path("/sys/class/hwmon").glob("hwmon*")):
        name = (path / "name").read_text().strip()
        if name in {"k10temp", "amdgpu"}:
            sensors[name] = read_number(path / "temp1_input")
    gpu = {path.name: read_number(path)
           for path in Path("/sys/class/drm").glob("card*/device/mem_info_*_used")}
    return dict(seconds=time.time(), available_kib=mem["MemAvailable"],
                used_kib=mem["MemTotal"] - mem["MemAvailable"],
                swap_used_kib=mem["SwapTotal"] - mem["SwapFree"],
                swap_in_pages=int(vm["pswpin"]), swap_out_pages=int(vm["pswpout"]), psi={k: float(v) for k, v in psi.items()},
                temperature_millic=sensors, gpu_bytes=gpu)


def guard(start, current):
    if current["available_kib"] < 2 * 1024**2:
        return "MemAvailable below 2 GiB"
    if current["swap_out_pages"] - start["swap_out_pages"] > 128 * 1024**2 / os.sysconf("SC_PAGE_SIZE"):
        return "More than 128 MiB swapped out during attempt"
    if current["psi"]["full"] >= 5:
        return "Memory PSI full avg10 at least 5%"
    if any((value or 0) >= 90000 for value in current["temperature_millic"].values()):
        return "CPU or GPU temperature at least 90 C"


def check_host(shared_port, since):
    if shared_port is not None:
        try:
            with urlopen(f"http://127.0.0.1:{shared_port}/api/ps", timeout=1) as response:
                if json.load(response)["models"]:
                    return "Shared Ollama instance has a resident model"
        except OSError:
            return "Shared Ollama status unavailable"
    result = subprocess.run(
        ["journalctl", "-k", "--since", f"@{since}", "--no-pager", "-o", "cat"],
        capture_output=True, text=True, timeout=3,
    )
    if re.search(r"out of memory: kill|oom-kill:|amdgpu.*(?:GPU reset|ring .*timeout|GPU fault)",
                 result.stdout, re.IGNORECASE):
        return "Kernel reported OOM or AMDGPU fault"


def stop(process):
    try:
        os.killpg(process.pid, signal.SIGTERM)
        process.wait(timeout=5)
    except ProcessLookupError:
        pass
    except subprocess.TimeoutExpired:
        os.killpg(process.pid, signal.SIGKILL)
        process.wait()


def attempt(args, directory, entry):
    initial = sample()
    since = int(time.time())
    reason = guard(initial, initial) or check_host(args.shared_port, since)
    if reason:
        return dict(status="guard_interrupted", reason=reason)
    env = dict(os.environ, OLLAMA_HOST=URL, OLLAMA_MODELS=str(args.store.resolve()),
               OLLAMA_DEBUG="1", OLLAMA_IGPU_ENABLE="1", OLLAMA_VULKAN="1",
               OLLAMA_FLASH_ATTENTION="true", OLLAMA_NUM_PARALLEL="1",
               OLLAMA_MAX_LOADED_MODELS="1", OLLAMA_KV_CACHE_TYPE=entry["cache"],
               OLLAMA_CONTEXT_LENGTH=str(entry["context"]), OLLAMA_NOPRUNE="1",
               BENCH_OUTPUT_DIR=str(directory), OLLAMA_BENCH_URL=URL,
               ADVANCED_NUM_CTX=str(entry["context"]))
    with (directory / "runner.log").open("w") as log:
        runner = subprocess.Popen(["ollama", "serve"], env=env, stdout=log, stderr=log,
                                  start_new_session=True)
        try:
            for _ in range(60):
                if runner.poll() is not None:
                    raise RuntimeError("Private Ollama server failed to start")
                try:
                    api("version", timeout=1)
                    break
                except OSError:
                    time.sleep(0.25)
            else:
                raise RuntimeError("Private Ollama startup timeout")
            installed = next(row for row in api("tags")["models"] if row["name"] == entry["model"])
            if installed["size"] > 20_000_000_000:
                raise RuntimeError("Model exceeds the 20 GB limit")
            entry["digest"] = installed["digest"]
            save(directory / "run.json", entry)
            command = [sys.executable, __file__, "--worker", entry["model"], entry["family"],
                       str(directory), str(entry["context"])]
            if entry["family"] == "Agentic V3":
                command = [sys.executable, str(ROOT / "scripts/advanced_v3.py"), entry["model"], str(directory)]
            start = next_check = time.monotonic()
            deadline = DEADLINES.get(entry["family"], 240)
            with (directory / "worker.log").open("w") as log_worker, (directory / "memory.jsonl").open("w", buffering=1) as memory:
                worker = subprocess.Popen(command, env=env, stdout=log_worker, stderr=log_worker,
                                          start_new_session=True)
                try:
                    while worker.poll() is None:
                        current = sample()
                        memory.write(json.dumps(current) + "\n")
                        reason = guard(initial, current)
                        now = time.monotonic()
                        if now >= next_check:
                            reason = reason or check_host(args.shared_port, since)
                            next_check = now + 5
                        if reason:
                            return dict(status="guard_interrupted", reason=reason)
                        if time.monotonic() - start > deadline:
                            return dict(status="timed_out", seconds=deadline)
                        time.sleep(1)
                    if worker.returncode:
                        error = directory / "error.json"
                        if error.exists():
                            reason = json.loads(error.read_text())["reason"]
                            return dict(status="execution_error", returncode=worker.returncode, reason=reason)
                        return dict(status="execution_error", returncode=worker.returncode)
                finally:
                    stop(worker)
            if entry["family"] == "memory":
                resident = json.loads((directory / "result.json").read_text())["models"]
                if not resident or resident[0].get("context_length", 0) < entry["context"]:
                    return dict(status="load_unverified", reason="Requested context is not resident")
                log.flush()
                actual = log_metrics((directory / "runner.log").read_text(errors="replace"))
                if (not actual["offloaded_layers"] or actual["flash"] != "enabled"
                        or actual["k_type"] != entry["cache"] or actual["v_type"] != entry["cache"]):
                    return dict(status="profile_unverified", reason="GPU, Flash Attention or KV cache differs",
                                effective=actual)
            if entry["family"] == "Agentic V3":
                report = next(directory.glob("*-agentic-v3.json"))
                try:
                    result = validate(json.loads(report.read_text()), ROOT / "scripts/agentic_v3.py")
                except SyntaxError:
                    result = {"public_function_signatures_match": False, "reason": "invalid_python"}
                save(directory / "independent-validation.json", result)
            return dict(status="completed", seconds=time.monotonic() - start)
        finally:
            stop(runner)


def worker(model, family, directory, context):
    path = Path(directory)
    if family == "memory":
        result = api("generate", dict(model=model, prompt="Reply with the word ready.",
                                     stream=False, think=False, options=dict(num_ctx=int(context),
                                     num_predict=32)), timeout=220)
        save(path / "response.json", result)
        save(path / "result.json", api("ps"))
    else:
        save(path / "result.json", run(model, family, path, int(context)))


def main():
    if sys.argv[1:2] == ["--worker"]:
        try:
            worker(*sys.argv[2:])
        except HTTPError as error:
            body = json.loads(error.read())
            save(Path(sys.argv[4]) / "error.json", {"http_status": error.code, "reason": body.get("error", str(error))})
            raise
        return
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("store", type=Path)
    parser.add_argument("--shared-port", type=int)
    args = parser.parse_args()
    args.output = args.output.resolve()
    args.output.mkdir(parents=True, exist_ok=True)
    with (args.output / ".lock").open("w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        for entry in json.loads(args.plan.read_text()):
            if entry.get("record_only"):
                continue
            if not re.fullmatch(r"[a-z0-9_-]+", entry["id"]):
                raise ValueError(f"Invalid attempt identifier: {entry['id']}")
            directory = args.output / entry["id"]
            directory.mkdir(exist_ok=True)
            checkpoint = directory / "run.json"
            if checkpoint.exists():
                previous = json.loads(checkpoint.read_text())
                if any(previous.get(key) != value for key, value in entry.items()):
                    raise ValueError(f"Plan changed for existing attempt {entry['id']}")
                if previous["status"] != "started":
                    continue
                archive = args.output / "interrupted"
                archive.mkdir(exist_ok=True)
                directory.rename(archive / f"{entry['id']}-{time.time_ns()}")
                directory.mkdir()
            parent_id = entry.get("requires")
            if parent_id:
                parent = args.output / parent_id / "run.json"
                if not parent.exists() or json.loads(parent.read_text())["status"] != "completed":
                    print(entry["id"], "waiting for", parent_id, flush=True)
                    continue
            entry["status"] = "started"
            save(checkpoint, entry)
            try:
                entry.update(attempt(args, directory, entry))
            except (OSError, RuntimeError, StopIteration) as error:
                entry.update(status="execution_error", reason=str(error))
            save(checkpoint, entry)
            print(entry["id"], entry["status"], flush=True)
            if entry["status"] == "guard_interrupted":
                break


if __name__ == "__main__":
    main()
