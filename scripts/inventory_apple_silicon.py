"""Capture scoped, publication-safe Apple Silicon qualification metadata."""
import json
from pathlib import Path
import re
import subprocess

from campaign_macos import MACHINE, ROOT, save


def capture(*args):
    return subprocess.check_output(args, text=True, timeout=60)


def main():
    directory = MACHINE / "results/apple-silicon"
    directory.mkdir(parents=True, exist_ok=True)
    metal = json.loads(capture("swift", str(ROOT / "scripts/fixtures/metal_memory.swift")))
    vm = capture("vm_stat")
    pressure = capture("memory_pressure", "-Q")
    rss = {"docker_backend": 0, "docker_virtualization_helper": 0, "linux_vm_process": 0}
    names = {"com.docker.backend": "docker_backend", "com.docker.virtualization": "docker_virtualization_helper",
             "com.apple.Virtualization.VirtualMachine": "linux_vm_process"}
    for line in capture("ps", "-axo", "rss=,comm=").splitlines():
        count, name = line.strip().split(maxsplit=1)
        if Path(name).name in names:
            rss[names[Path(name).name]] += int(count) * 1024
    gpu_sysctls = {}
    for key in ("iogpu.wired_limit_mb", "iogpu.wired_lwm_mb", "iogpu.dynamic_lwm",
                "iogpu.disable_wired_collector", "hw.memsize", "hw.memsize_usable"):
        result = subprocess.run(["sysctl", "-n", key], capture_output=True, text=True, timeout=10)
        gpu_sysctls[key] = int(result.stdout.strip()) if result.returncode == 0 else None
    docker = json.loads(capture("docker", "info", "--format", '{"vcpus":{{.NCPU}},"vm_memory_bytes":{{.MemTotal}}}'))
    data = {"metal": metal, "sysctls_read_only": gpu_sysctls, "docker": dict(docker, host_rss_bytes=rss),
            "memory_pressure": pressure.splitlines(), "vm_stat": vm.splitlines(),
            "swap": capture("sysctl", "-n", "vm.swapusage").strip(),
            "thermal": capture("pmset", "-g", "therm").splitlines(),
            "power_source": capture("pmset", "-g", "batt").splitlines()[0],
            "low_power_mode": bool(re.search(r"lowpowermode\s+1\b", capture("pmset", "-g")))}
    server_log = Path.home() / ".ollama/logs/server.log"
    if server_log.exists():
        configs = [line for line in server_log.read_text(errors="replace").splitlines() if 'msg="server config"' in line]
        if configs:
            data["initial_ollama_env"] = {
                name: (match[1] or None) if (match := re.search(r"\b" + name + r":([^\s\"]*)", configs[-1])) else None
                for name in ("OLLAMA_CONTEXT_LENGTH", "OLLAMA_FLASH_ATTENTION", "OLLAMA_KV_CACHE_TYPE",
                             "OLLAMA_MAX_LOADED_MODELS", "OLLAMA_NUM_PARALLEL", "OLLAMA_NO_CLOUD")
            }
    save(directory / "initial.json", data)


if __name__ == "__main__":
    main()
