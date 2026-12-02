"""Qualify Ollama on Apple Silicon without changing persistent OS settings."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
from urllib.request import build_opener, ProxyHandler, Request
from uuid import uuid4

from campaign_macos import MACHINE, ROOT, save
from run_macos_campaign import bounded

APP = 11434
PROFILE = 11435
STATE = MACHINE / "results/apple-silicon"
RUNS = MACHINE / "results/data"
OPENER = build_opener(ProxyHandler({}))
LRU = (ROOT / "prompts/lru.txt").read_text().rstrip("\n")
SHORT = "Return only the integer result of 17 multiplied by 23."
SUSTAINED = ("Write an approximately 350-word explanation of how a hash table resizes. "
             "Use plain paragraphs and cover load factor, rehashing and amortized cost.")
PROFILES = {
    "parallel-1": {"NUM_PARALLEL": "1"},
    "single-model": {"NUM_PARALLEL": "1", "MAX_LOADED_MODELS": "1"},
    "flash": {"NUM_PARALLEL": "1", "MAX_LOADED_MODELS": "1", "FLASH_ATTENTION": "true"},
    "fp16": {"NUM_PARALLEL": "1", "MAX_LOADED_MODELS": "1", "FLASH_ATTENTION": "true", "KV_CACHE_TYPE": "f16"},
}
PROFILES["q8"] = dict(PROFILES["fp16"], KV_CACHE_TYPE="q8_0")
for ctx in (4096, 8192, 16384, 32768):
    PROFILES[f"context-{ctx}"] = dict(PROFILES["q8"], CONTEXT_LENGTH=str(ctx))


def request(port, endpoint, payload=None, timeout=10):
    data = None if payload is None else json.dumps(payload).encode()
    return OPENER.open(Request(f"http://127.0.0.1:{port}/api/{endpoint}", data,
                               {"Content-Type": "application/json"}), timeout=timeout)


def query(port, endpoint, payload=None):
    with request(port, endpoint, payload) as response:
        return json.load(response)


def unload(port, model):
    query(port, "generate", {"model": model, "keep_alive": 0})
    for _ in range(25):
        if not query(port, "ps")["models"]:
            return
        time.sleep(0.2)
    raise RuntimeError("The previous model did not unload")


def worker(port, path):
    from score_macos import score_code, score_context

    record = json.loads(path.read_text())
    model = record["model"]
    get_model = {"model": model}
    show = query(port, "show", get_model)
    if show.get("remote_model") or show.get("remote_host"):
        raise ValueError("Remote model disallowed")
    record["resident_before"] = query(port, "ps")["models"]
    if record["phase_requested"] == "unloaded":
        unload(port, model)
    task = record["family"]
    is_lru = task in {"apple-baseline-lru", "apple-profile-lru", "apple-lru-no-thinking"}
    is_long = task == "apple-context-long"
    options = dict(record.get("options", {}))
    if not is_lru:
        options.update(num_predict=512 if task == "apple-sustained" or is_long else 128, temperature=0, seed=42)
    prompt = LRU if is_lru else SUSTAINED if task == "apple-sustained" else SHORT
    if is_long:
        prompt = (ROOT / "prompts/long-context.txt").read_text().rstrip("\n")
    payload = dict(get_model, prompt=prompt, stream=True, options=options)
    if not is_lru or task == "apple-lru-no-thinking":
        payload["think"] = False
    monitor = subprocess.Popen(
        ["bash", str(ROOT / "scripts/monitor-macos.sh")],
        stdout=(path.parent / "memory.log").open("w"),
        env=dict(os.environ, BENCH_MONITOR_PORT=str(port)),
    )
    started = time.monotonic()
    try:
        combined = {"response": "", "thinking": ""}
        with request(port, "generate", payload, timeout=180) as response, (
            path.parent / "response.ndjson"
        ).open("w", buffering=1) as log:
            for line in response:
                chunk = json.loads(line)
                log.write(line.decode())
                for key in ("response", "thinking"):
                    combined[key] += chunk.get(key, "")
                if chunk.get("done"):
                    combined.update({key: value for key, value in chunk.items() if key not in combined})
        if not combined.get("done"):
            raise RuntimeError("Stream ended before final metrics")
        save(path.parent / "response.json", combined)
        record["resident"] = query(port, "ps")["models"]
        record["metrics"] = {key: value for key, value in combined.items()
                             if key.endswith(("_duration", "_count")) or key == "done_reason"}
        if is_lru:
            record["quality"] = score_code("LRU", combined["response"], ROOT / "scripts/fixtures/bugfix_reference.py")
        elif is_long:
            record["quality"] = score_context(combined["response"])
        else:
            record["quality"] = ({"nonempty": bool(combined["response"].strip())}
                                 if task == "apple-sustained" else
                                 {"exact_expected_output": combined["response"].strip() == "391"})
        record["status"] = "completed"
    finally:
        monitor.terminate()
        monitor.wait()
        record["wall_seconds"] = time.monotonic() - started
        save(path, record)


class QualificationGuard(RuntimeError):
    """The worker stopped at a measured resource or exclusivity threshold."""


def measure(port, model, family, profile, repetition, policy, context=None, deadline=240):
    key = {"model": model["name"], "digest": model["digest"], "family": family,
           "profile": profile, "repetition": repetition, "context": context}
    for path in RUNS.glob("*/run.json"):
        previous = json.loads(path.read_text())
        if all(previous.get(field) == value for field, value in key.items()) and previous["status"] != "interrupted":
            return previous
    folder = RUNS / str(uuid4())
    folder.mkdir()
    path = folder / "run.json"
    record = dict(key, phase_requested=policy, historical=False, deadline_seconds=deadline,
                  status="interrupted", options={"num_ctx": context} if context else {})
    save(path, record)
    print(f"{folder.name} {family} {profile} {model['name']} {repetition}", flush=True)
    def other_server_guard():
        return "external_inference_guard" if port != APP and query(APP, "ps")["models"] else None

    start = time.monotonic()
    status = bounded([sys.executable, __file__, "--worker", str(port), str(path)], deadline,
                     folder / "worker.log", other_server_guard)
    record = json.loads(path.read_text())
    if record["status"] != "completed":
        record.update(status="timed_out" if status == "deadline" else "failed", reason=status,
                      wall_seconds=time.monotonic() - start)
        save(path, record)
        unload(port, model["name"])
    if status.endswith("_guard"):
        raise QualificationGuard(status)
    return record


def find_model(port, model):
    return next(tag for tag in query(port, "tags")["models"] if tag["name"] == model)


def clean_log(source, destination):
    approved = ("server config", "MLX engine", "request scheduler", "automatic parallelism",
                "KV cache", "kv cache", "flash attention", "inference compute", "available memory",
                "memory.required", "n_ctx", "offload", "truncating")
    with source.open(errors="replace") as stream:
        lines = [line for line in stream if any(marker in line for marker in approved)]
    rendered = "".join(lines)
    rendered = re.sub(r"/(?:Users|private|var)/[^\s,\"]+", "<local-path>", rendered)
    rendered = re.sub(r"(HTTPS?_PROXY|NO_PROXY|http_proxy|https_proxy|no_proxy):\s*[^\s\"]+", r"\1:<redacted>", rendered)
    if not destination.exists() or "MLX engine" in rendered or "llama_context:" in rendered:
        destination.write_text(rendered)


def start_server(name, profile):
    logfile = ROOT / ".git" / f"apple-ollama-{name}.log"
    env = {key: value for key, value in os.environ.items() if not key.startswith("OLLAMA_")}
    env.update({f"OLLAMA_{key}": value for key, value in profile.items()})
    env.update(OLLAMA_HOST=f"127.0.0.1:{PROFILE}", OLLAMA_NO_CLOUD="1", OLLAMA_NOPRUNE="1")
    with logfile.open("w") as stream:
        server = subprocess.Popen(["ollama", "serve"], env=env, stdout=stream, stderr=subprocess.STDOUT)
    for _ in range(40):
        if server.poll() is not None:
            break
        try:
            if query(PROFILE, "version"):
                return server, logfile
        except OSError:
            time.sleep(0.25)
    server.terminate()
    server.wait()
    raise RuntimeError("Temporary Ollama did not start")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--worker", nargs=2)
    parser.add_argument("--baseline-only", action="store_true")
    parser.add_argument("--profiles-only", action="store_true")
    parser.add_argument("--long-context", action="store_true")
    args = parser.parse_args()
    if args.worker:
        worker(int(args.worker[0]), Path(args.worker[1]))
        return
    STATE.mkdir(parents=True, exist_ok=True)
    with (ROOT / ".git/macos-campaign.lock").open("w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        model = find_model(APP, "qwen3.5:4b")
        if any(tag["name"] != model["name"] for tag in query(APP, "ps")["models"]):
            raise RuntimeError("The existing server has an unrelated loaded model")
        if not args.profiles_only:
            for repetition in range(1, 4):
                measure(APP, model, "apple-baseline-lru", "existing", repetition,
                        "unloaded" if repetition == 1 else "warm")
        if args.baseline_only:
            return
        unload(APP, model["name"])
        for name, profile in PROFILES.items():
            if query(APP, "ps")["models"]:
                raise RuntimeError("Existing server started an inference workload")
            server, log = start_server(name, profile)
            try:
                measure(PROFILE, model, "apple-profile-short", name, 1, "unloaded", deadline=120)
                if args.long_context and name.startswith("context-"):
                    measure(PROFILE, model, "apple-context-long", name, 1, "unloaded", deadline=240)
            finally:
                server.terminate()
                server.wait(timeout=20)
                clean_log(log, STATE / f"{name}.log")


if __name__ == "__main__":
    main()
