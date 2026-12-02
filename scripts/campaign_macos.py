"""Run sequential historical macOS reproductions with one JSON per attempt."""
import argparse
import csv
import json
import os
import re
import socket
from pathlib import Path
import subprocess
import time
from urllib.error import HTTPError
from urllib.request import build_opener, ProxyHandler, Request
from uuid import uuid4

from score_macos import score_code, score_context
from validate_agentic_v3 import validate

ROOT = Path(__file__).resolve().parents[1]
MACHINE = ROOT / "machines/macbook-air-m2-24gb"
DATA = MACHINE / "results/data"
PORT = int(os.environ.get("BENCH_OLLAMA_PORT", "11434"))
URL = f"http://127.0.0.1:{PORT}"
OPENER = build_opener(ProxyHandler({}))
PROMPTS = {"LRU": "lru.txt", "long-context": "long-context.txt", "BugFix": "bugfix-original.txt"}
DEADLINES = {"LRU": 600, "long-context": 900, "BugFix": 600, "Tool Calling": 1550, "Agentic V1": 1800, "Agentic V2": 1800, "Agentic V3": 1800}


def api(endpoint, payload=None, timeout=10):
    data = None if payload is None else json.dumps(payload).encode()
    request = Request(URL + "/api/" + endpoint, data, {"Content-Type": "application/json"})
    with OPENER.open(request, timeout=timeout) as response:
        return json.load(response)


def streaming_generate(payload, directory, timeout):
    request = Request(URL + "/api/generate", json.dumps(dict(payload, stream=True)).encode(),
                      {"Content-Type": "application/json"})
    output = {"response": "", "thinking": ""}
    start = time.monotonic()
    with OPENER.open(request, timeout=timeout) as response, (
        directory / "response.ndjson"
    ).open("w", buffering=1) as stream:
        for line in response:
            chunk = json.loads(line)
            stream.write(line.decode())
            for key in ("response", "thinking"):
                output[key] += chunk.get(key, "")
            if chunk.get("done"):
                output.update({key: value for key, value in chunk.items() if key not in output})
                return output
            if time.monotonic() - start > timeout:
                raise TimeoutError("Generation deadline reached")
    raise ValueError("Generation ended before final metrics")


def save(path, result):
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
    temp.replace(path)


def run(model, family, directory, context):
    if family in PROMPTS:
        options = {"num_ctx": context}
        payload = {"model": model, "stream": False, "options": options}
        prompt = ROOT / "prompts" / PROMPTS[family]
        payload["prompt"] = prompt.read_text()
        if family != "LRU":
            payload["think"] = False
        if family == "BugFix":
            options.update(num_predict=2048, temperature=0, seed=42)
        response = (streaming_generate(payload, directory, DEADLINES[family]) if family == "LRU"
                    else api("generate", payload, DEADLINES[family]))
        save(directory / "response.json", response)
        processor = api("ps").get("models", [])
        content = response.get("response", "")
        quality = (score_context(content) if family == "long-context" else
                   score_code(family, content, ROOT / "scripts/fixtures/bugfix_reference.py"))
        return {"options": options, "resident": processor, "quality": quality, "metrics": {
            key: value for key, value in response.items()
            if key.endswith(("_duration", "_count")) or key == "done_reason"
        }}
    if family in {"Tool Calling", "Agentic V1"}:
        command = ["python3", str(ROOT / "scripts/replay_historical.py"), family, model]
    else:
        command = ["python3", str(ROOT / f"scripts/agentic_v{family[-1]}.py"), model]
    log_path = directory / "agent.log"
    try:
        with log_path.open("w") as log:
            subprocess.run(command,
                           env=dict(os.environ, BENCH_OUTPUT_DIR=str(directory), OLLAMA_BENCH_URL=URL),
                           stdout=log, stderr=subprocess.STDOUT, check=True, timeout=DEADLINES[family])
    finally:
        if log_path.exists():
            text = log_path.read_text(errors="replace").replace(str(ROOT) + "/", "./")
            text = re.sub(r"/(?:Users|private/var)/[^\s'\"]+", "<local-path>", text)
            log_path.write_text(text)
    report = next(path for path in directory.glob("*.json") if path.name != "run.json")
    if family == "Agentic V3":
        result = validate(json.loads(report.read_text()), ROOT / "scripts/agentic_v3.py")
        save(directory / "independent-validation.json", result)
    return {"report": report.name}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", required=True)
    parser.add_argument("--family", choices=DEADLINES, required=True)
    parser.add_argument("--repeat", type=int, default=1)
    parser.add_argument("--context", type=int)
    args = parser.parse_args()
    with (MACHINE / "historical-matrix.csv").open() as matrix:
        reference = next(row for row in csv.DictReader(matrix) if row["model"] == args.model)
    context = args.context or (4096 if args.family == "LRU" else 32768)
    if args.model == "qwen3.5:4b" and args.family == "LRU":
        # The three historical-prompt qualification attempts used the same cap.
        DEADLINES[args.family] = 240
    model_info = next(row for row in api("tags")["models"] if row["name"] == args.model)
    for repetition in range(1, args.repeat + 1):
        phase = "warm" if repetition > 1 and args.family in PROMPTS else "unloaded"
        key = {"model": args.model, "family": args.family, "context": context,
               "profile": os.environ.get("BENCH_PROFILE", "existing"),
               "repetition": repetition, "phase_requested": phase, "digest": model_info["digest"]}
        if any(all(done.get(k) == v for k, v in key.items()) and done["status"] in {"completed", "timed_out"}
               for done in (json.loads(p.read_text()) for p in DATA.glob("*/run.json"))):
            continue
        before = api("ps")["models"]
        if any(loaded["name"] != args.model for loaded in before):
            raise RuntimeError("Another model is active")
        if phase == "unloaded":
            for loaded in before:
                api("generate", {"model": args.model, "keep_alive": 0})
        elif not before:
            api("generate", {"model": args.model, "keep_alive": "5m", "options": {"num_ctx": context}}, timeout=60)
        directory = DATA / str(uuid4())
        directory.mkdir(parents=True)
        path = directory / "run.json"
        record = dict(key, historical=reference[args.family] != "", status="interrupted",
                      deadline_seconds=DEADLINES[args.family], model_metadata=model_info["details"],
                      model_size_bytes=model_info["size"], resident_before=before)
        save(path, record)
        print(directory.name, args.model, args.family, repetition, flush=True)
        with (directory / "memory.log").open("w") as memory:
            monitor = subprocess.Popen(["bash", str(ROOT / "scripts/monitor-macos.sh")],
                                       stdout=memory, stderr=subprocess.DEVNULL,
                                       env=dict(os.environ, BENCH_MONITOR_PORT=str(PORT)))
            started = time.monotonic()
            try:
                record.update(run(args.model, args.family, directory, context))
                record["status"] = "completed"
            except (TimeoutError, socket.timeout, subprocess.TimeoutExpired) as error:
                record.update(status="timed_out", failure_type=type(error).__name__)
                if args.family in PROMPTS:
                    api("generate", {"model": args.model, "keep_alive": 0})
            except HTTPError as error:
                record.update(status="failed", failure_type=type(error).__name__, http_status=error.code)
            except (OSError, ValueError, subprocess.SubprocessError) as error:
                record.update(status="failed", failure_type=type(error).__name__)
            finally:
                monitor.terminate()
                monitor.wait()
                record["wall_seconds"] = time.monotonic() - started
                save(path, record)


if __name__ == "__main__":
    main()
