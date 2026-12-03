"""Run a Python unit-test project with the published Docker resource limits."""
import os
import subprocess
from uuid import uuid4

IMAGE = "python:3.12-slim"


def docker_session_label():
    session = os.environ.get("BENCH_DOCKER_SESSION")
    return ["--label", f"local-ai-benchmark.session={session}"] if session else []


def run_tests(root, pattern):
    name = "mac-bench-" + uuid4().hex
    root.chmod(0o755)
    cmd = ["docker", "run", "--rm", "--pull", "never", *docker_session_label(), "--name", name,
           "--network", "none", "--read-only", "--cap-drop", "ALL",
           "--security-opt", "no-new-privileges", "--user", "65534:65534",
           "--pids-limit", "32", "--memory", "256m", "--cpus", "1",
           "--tmpfs", "/tmp:rw,noexec,nosuid,size=32m",
           "--mount", f"type=bind,src={root},dst=/project,readonly",
           "-w", "/project", IMAGE, "python", "-B", "-m", "unittest",
           "discover", "-v", "-p", pattern]
    try:
        result = subprocess.run(cmd, capture_output=True, timeout=30)
        return {"returncode": result.returncode,
                "output": (result.stdout + result.stderr).decode(errors="replace")}
    except subprocess.TimeoutExpired:
        return {"returncode": 124, "output": "Test execution timeout"}
    finally:
        subprocess.run(["docker", "rm", "-f", name], capture_output=True, timeout=15)
