"""Run focused Qwen cache trials and progressive Gemma qualification."""
import fcntl
import json
import os
import subprocess

import advanced_macos as bench
from campaign_macos import ROOT, save
from docker_2g_macos import configuration

OUT = bench.OUT.parent / "final/results"
TASKS = {"BugFix": 180, "Tool Calling": 420, "Agentic V3": 1200}


def has_guard(group):
    for path in (OUT / group).glob("*/run.json"):
        if json.loads(path.read_text())["status"].endswith("_guard"):
            return True
    return False


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    bench.OUT = OUT
    with (ROOT / ".git/macos-campaign.lock").open("w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        settings = configuration()
        if not (OUT / "initial.json").exists():
            save(OUT / "initial.json", {
                "docker": settings, "system": bench.snapshot(),
                "boot_time": subprocess.check_output(["sysctl", "-n", "kern.boottime"], text=True).strip(),
                "ollama_loaded": len(bench.query(bench.APP, "ps")["models"]),
                "reboot_initiated": False,
            })
        os.environ.pop("ADVANCED_NUM_CTX", None)
        os.environ.pop("ADVANCED_DEFER_DOCKER", None)
        for rep in range(1, 4):
            for name in ("f16", "q8_0", "q4_0"):
                profile = dict(bench.BASE, FLASH_ATTENTION="true", KV_CACHE_TYPE=name)
                bench.suite(f"final-qwen-{name}-r{rep}", profile, bench.GGUF, {"Agentic V3": 1200})
        for context in (4096, 8192, 16384, 32768):
            os.environ["ADVANCED_NUM_CTX"] = str(context)
            profile = dict(bench.BASE, CONTEXT_LENGTH=str(context))
            group = f"final-gemma-{context}"
            tasks = TASKS if context in (4096, 32768) else {"load-4k": 150}
            bench.suite(group, profile, "gemma4:26b-a4b", tasks)
            if has_guard(group):
                save(OUT / "gemma-escalation.json", {"stopped_at_context": context, "reason": "resource_guard"})
                if context == 4096 and not bench.conditions():
                    os.environ["ADVANCED_NUM_CTX"] = "2048"
                    bench.suite("final-gemma-2048", dict(bench.BASE, CONTEXT_LENGTH="2048"),
                                "gemma4:26b-a4b", TASKS)
                break


if __name__ == "__main__":
    main()
