"""Measure the 2 GiB Docker configuration using the published benchmark fixtures."""
import fcntl
import json
import subprocess
import tempfile
import time
from pathlib import Path

import advanced_macos as bench
from campaign_macos import ROOT, save

OUT = bench.OUT.parent / "docker-2g/results"


def configuration():
    settings = json.loads(subprocess.check_output(
        ["docker", "info", "--format", '{"cpus":{{.NCPU}},"memory_bytes":{{.MemTotal}}}']))
    if settings != {"cpus": 2, "memory_bytes": 2062344192}:
        raise RuntimeError(f"Unexpected VM configuration: {settings}")
    return settings


def reference(settings):
    times = []
    with tempfile.TemporaryDirectory() as work:
        Path(work).chmod(0o755)
        for _ in range(5):
            command = ["docker", "run", "--rm", "--pull", "never", "--network", "none", "--read-only",
                       "--cap-drop", "ALL", "--security-opt", "no-new-privileges", "--user", "65534:65534",
                       "--pids-limit", "32", "--memory", "256m", "--cpus", "1",
                       "--tmpfs", "/tmp:rw,noexec,nosuid,size=32m",
                       "--mount", f"type=bind,src={work},dst=/project,readonly", "-w", "/project",
                       "-e", "PYTHONDONTWRITEBYTECODE=1", "python:3.12-slim", "python", "-B", "-c", "pass"]
            start = time.monotonic()
            subprocess.run(command, check=True, timeout=30)
            times.append(time.monotonic() - start)
    save(OUT / "docker-reference.json", {"configuration": settings, "seconds": times,
                         "fixture": "python:3.12-slim python -B -c pass, original V3 restrictions",
                         "system": bench.snapshot()})


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    bench.OUT = OUT
    with (ROOT / ".git/macos-campaign.lock").open("w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        settings = configuration()
        if not (OUT / "docker-reference.json").exists():
            reference(settings)
        for group, model in (("qwen-mlx", bench.MLX), ("qwen-gguf", bench.GGUF)):
            bench.suite("docker2g-" + group, bench.BASE, model, {"Agentic V3": 1200})
        for group, model in (("lfm24", "lfm2.5:24b"), ("gemma26", "gemma4:26b-a4b"), ("inkling", bench.INKLING)):
            bench.suite("docker2g-" + group, bench.BASE, model, {"load-4k": 150, "cache-long": 420})


if __name__ == "__main__":
    main()
