"""Run the complementary local benchmarks in a separate result directory."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
from unittest.mock import patch
import urllib.request

import campaign_macos as bench
from profile_apple_silicon import APP, PROFILE, clean_log, query, start_server, unload
from run_macos_campaign import bounded, conditions
from validate_agentic_v3 import validate
from score_macos import score_code, score_context
from replay_historical import replay

OUT = bench.MACHINE / "advanced/results"
MLX = "qwen3.5:4b"
GGUF = "qwen3.5:4b-q4_K_M"
INKLING = "inkling2-mini-iq4-nl:latest"
FAMILIES = {"LRU": 240, "long-context": 420, "BugFix": 180, "Tool Calling": 420, "Agentic V3": 1200}
BASE = {"NUM_PARALLEL": "1", "MAX_LOADED_MODELS": "1"}


def capture(args):
    p = subprocess.run(args, text=True, capture_output=True, timeout=15)
    return p.stdout if p.returncode == 0 else None


def snapshot():
    return {
        "vm_stat": capture(["vm_stat"]),
        "pressure": capture(["memory_pressure", "-Q"]),
        "swap": capture(["sysctl", "-n", "vm.swapusage"]),
        "docker_vm_configured_bytes": capture(["docker", "info", "--format", "{{.MemTotal}}"]),
        "docker_process_rss_kib": [
            int(line.split()[0]) for line in (capture(["ps", "-axo", "rss=,comm="]) or "").splitlines()
            if "com.docker.backend" in line or "com.apple.Virtualization.VirtualMachine" in line
        ],
    }


def tool_calling_at_context(model, directory, context):
    open_url = urllib.request.urlopen

    def request(req, *args, **kwargs):
        payload = json.loads(req.data)
        payload["options"]["num_ctx"] = context
        req.data = json.dumps(payload).encode()
        return open_url(req, *args, **kwargs)

    argv = ["replay_historical.py", "Tool Calling", model]
    with patch.object(urllib.request, "urlopen", request), patch.object(sys, "argv", argv):
        with patch.dict(os.environ, {"BENCH_OUTPUT_DIR": str(directory), "OLLAMA_BENCH_URL": bench.URL}):
            replay("Tool Calling")
    path = next(item for item in directory.glob("*-toolcalling.json"))
    return {"report": path.name, "options": {"num_ctx": context}}


def worker(family, model, directory):
    bench.PORT = PROFILE
    bench.URL = f"http://127.0.0.1:{PROFILE}"
    if family in FAMILIES or family in {"Agentic V1", "Agentic V2"}:
        if family == "Agentic V3":
            env = dict(os.environ, BENCH_OUTPUT_DIR=str(directory), OLLAMA_BENCH_URL=bench.URL)
            subprocess.run([sys.executable, str(bench.ROOT / "scripts/advanced_v3.py"), model, str(directory)],
                           env=env, check=True)
            report = next(directory.glob("*-agentic-v3.json"))
            bench.save(directory / "independent-validation.json",
                       validate(json.loads(report.read_text()), bench.ROOT / "scripts/agentic_v3.py"))
            return {"report": report.name}
        override = os.environ.get("ADVANCED_NUM_CTX")
        if override and family == "Tool Calling":
            return tool_calling_at_context(model, directory, int(override))
        context = int(override) if override else 4096 if family == "LRU" else 32768
        if os.environ.get("ADVANCED_DEFER_DOCKER") and family in {"LRU", "BugFix"}:
            with patch.object(bench, "score_code", return_value={"docker_tests_deferred": True}):
                return bench.run(model, family, directory, context)
        return bench.run(model, family, directory, context)
    context = int(os.environ.get("ADVANCED_NUM_CTX", 32768 if family in {"cache-long", "cache-decode"} else 4096))
    options = {"num_ctx": context, "num_predict": 512 if family in {"cache-long", "cache-decode"} else 32,
               "temperature": 0, "seed": 42}
    prompt = ((bench.ROOT / "prompts/long-context.txt").read_text() if family == "cache-long"
              else "Return only the integer result of 17 multiplied by 23.")
    if family == "cache-decode":
        prompt = ("Write a continuous numbered list of 300 distinct short sentences about gardening. "
                  "Use one sentence per line and no summary.")
    result = bench.api("generate", {"model": model, "prompt": prompt, "stream": False,
                                   "think": False, "options": options}, timeout=420)
    bench.save(directory / "response.json", result)
    quality = (score_context(result["response"]) if family == "cache-long"
               else {"exact": result["response"].strip() == "391"} if family == "load-4k"
               else {"output_lines": len(result["response"].strip().splitlines())})
    return {"quality": quality, "resident": bench.api("ps")["models"], "options": options}


def guarded_run(group, model, family, deadline):
    directory = OUT / group / family
    directory.mkdir(parents=True, exist_ok=True)
    file = directory / "run.json"
    if file.exists() and json.loads(file.read_text())["status"] != "interrupted":
        return json.loads(file.read_text())["status"]
    if query(APP, "ps")["models"] or conditions():
        raise RuntimeError("Host safety or Ollama exclusivity preflight failed")
    unload(PROFILE, model)
    record = {"model": model, "family": family, "deadline_seconds": deadline, "status": "interrupted"}
    bench.save(file, record)
    with (directory / "memory.log").open("w") as log:
        monitor = subprocess.Popen(["bash", str(bench.ROOT / "scripts/monitor-macos.sh")],
                                   stdout=log, env=dict(os.environ, BENCH_MONITOR_PORT=str(PROFILE)))
        begin = time.monotonic()
        try:
            status = bounded([sys.executable, __file__, "--worker", family, model, str(directory)],
                             deadline, directory / "worker.log",
                             lambda: "external_inference_guard" if query(APP, "ps")["models"] else None)
        finally:
            monitor.terminate()
            monitor.wait()
        result = directory / "outcome.json"
        if status == "finished" and result.exists():
            record.update(json.loads(result.read_text()))
        record.update(status=status, wall_seconds=time.monotonic() - begin)
        bench.save(file, record)
        print(group, family, status, flush=True)
    unload(PROFILE, model)
    return status


def suite(group, profile, model, tasks):
    if query(APP, "ps")["models"] or conditions():
        raise RuntimeError("Host safety or Ollama exclusivity preflight failed")
    server, log = start_server("advanced-" + group, profile)
    dest = OUT / group
    dest.mkdir(parents=True, exist_ok=True)
    try:
        tag = next((r for r in query(PROFILE, "tags")["models"] if r["name"] == model), None)
        bench.save(dest / "model.json", {"artifact": tag, "environment": profile})
        if not tag:
            bench.save(dest / "status.json", {"status": "artifact_unavailable", "model": model})
            return
        for family, deadline in tasks.items():
            status = guarded_run(group, model, family, deadline)
            if status.endswith("_guard"):
                break
    finally:
        server.terminate()
        server.wait(timeout=20)
        clean_log(log, dest / "runner.log")
        collect_evidence(log, dest)


def collect_evidence(log, dest):
    evidence = []
    for line in log.read_text(errors="replace").splitlines():
        if re.search(r"flash.attn|flash attention|type_k|type_v|cache type|kv buffer|llama_kv_cache: size|error loading", line, re.I):
            if "server config" not in line:
                cleaned = re.sub(r"/(?:Users|private|var)/[^\s,\"]+", "<local-path>", line)
                cleaned = re.sub(r"--port \d+", "--port <ephemeral>", cleaned)
                evidence.append(cleaned.rstrip())
    if evidence:
        (dest / "runner-evidence.log").write_text("\n".join(evidence) + "\n")



def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--worker", nargs=3)
    parser.add_argument("--heavy", action="store_true")
    parser.add_argument("--collect-evidence", action="store_true")
    parser.add_argument("--comparative", action="store_true")
    parser.add_argument("--cache", action="store_true")
    parser.add_argument("--inkling-suite", action="store_true")
    parser.add_argument("--inkling-docker-off", action="store_true")
    parser.add_argument("--score-deferred", action="store_true")
    parser.add_argument("--inkling-short-4k", action="store_true")
    args = parser.parse_args()
    if args.worker:
        family, model, target = args.worker
        directory = Path(target)
        bench.save(directory / "outcome.json", worker(family, model, directory))
        return
    OUT.mkdir(parents=True, exist_ok=True)
    if args.collect_evidence:
        for directory in sorted(OUT.iterdir()):
            source = bench.ROOT / ".git" / f"apple-ollama-advanced-{directory.name}.log"
            if directory.is_dir() and source.is_file():
                collect_evidence(source, directory)
        return
    with (bench.ROOT / ".git/macos-campaign.lock").open("w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if args.heavy:
            info = capture(["docker", "info", "--format", "{{.MemTotal}}"])
            if info and int(info.strip() or "0") > 0:
                raise RuntimeError("Heavy trial requires Docker Desktop to be stopped")
            if not (OUT / "docker-off.json").exists():
                bench.save(OUT / "docker-off.json", snapshot())
            suite("gemma-4k-docker-off", BASE, "gemma4:26b-a4b", {"load-4k": 150})
            suite("inkling-4k-docker-off", BASE, INKLING, {"load-4k": 150})
        if args.comparative:
            bench.save(OUT / "docker-on.json", snapshot())
            if not capture(["docker", "image", "inspect", "python:3.12-slim", "--format", "{{.Id}}"]):
                raise RuntimeError("Docker image is unavailable")
            suite("qwen-mlx", BASE, MLX, FAMILIES)
            suite("qwen-gguf", BASE, GGUF, FAMILIES)
        if args.cache:
            for runner, model in (("mlx", MLX), ("gguf", GGUF)):
                for tag, flash, kv in (("off", "false", "f16"), ("f16", "true", "f16"),
                                       ("q8", "true", "q8_0"), ("q4", "true", "q4_0")):
                    suite(f"cache-{runner}-{tag}", dict(BASE, FLASH_ATTENTION=flash, KV_CACHE_TYPE=kv),
                          model, {"cache-long": 420, "cache-decode": 240})
        if args.inkling_docker_off:
            info = capture(["docker", "info", "--format", "{{.MemTotal}}"])
            if info and int(info.strip() or "0") > 0:
                raise RuntimeError("The offline Inkling attempt requires Docker stopped")
            os.environ["ADVANCED_DEFER_DOCKER"] = "1"
            suite("inkling-docker-off", BASE, INKLING,
                  {family: FAMILIES[family] for family in ("LRU", "long-context", "BugFix", "Tool Calling")})
        if args.inkling_short_4k:
            info = capture(["docker", "info", "--format", "{{.MemTotal}}"])
            if info and int(info.strip() or "0") > 0:
                raise RuntimeError("The reduced-context Inkling trial requires Docker stopped")
            os.environ["ADVANCED_NUM_CTX"] = "4096"
            os.environ["ADVANCED_DEFER_DOCKER"] = "1"
            suite("inkling-short-4k", BASE, INKLING,
                  {family: FAMILIES[family] for family in ("BugFix", "Tool Calling")})
        if args.score_deferred:
            for group, family in (("inkling-docker-off", "LRU"), ("inkling-docker-off", "BugFix"),
                                  ("inkling-short-4k", "BugFix")):
                directory = OUT / group / family
                response = directory / "response.json"
                if response.exists() and not (directory / "deferred-tests.json").exists():
                    result = json.loads(response.read_text())
                    bench.save(directory / "deferred-tests.json", score_code(
                        family, result["response"], bench.ROOT / "scripts/fixtures/bugfix_reference.py"))
        if args.inkling_suite:
            result = OUT / "inkling-4k-docker-off/load-4k/run.json"
            if result.exists() and json.loads(result.read_text())["status"] == "finished":
                suite("inkling-qualified", BASE, INKLING, dict(FAMILIES, **{"Agentic V1": 900, "Agentic V2": 1200}))


if __name__ == "__main__":
    main()
