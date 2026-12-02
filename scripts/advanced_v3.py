"""Measure request and Docker wall time around the unchanged Agentic V3 task."""
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import time
from unittest.mock import patch
import urllib.request

from campaign_macos import ROOT, save


def main():
    directory = Path(sys.argv[2])
    sys.argv[2:] = []
    events = []
    launch = subprocess.run
    open_url = urllib.request.urlopen
    context = os.environ.get("ADVANCED_NUM_CTX")

    def timed(kind, operation, *args, **kwargs):
        now = time.monotonic()
        try:
            return operation(*args, **kwargs)
        finally:
            events.append({"kind": kind, "seconds": time.monotonic() - now})
            save(directory / "timings.json", events)

    def docker(command, *args, **kwargs):
        kind = f"docker_{command[1]}" if command[0] == "docker" else "subprocess"
        return timed(kind, launch, command, *args, **kwargs)

    def request(req, *args, **kwargs):
        # V3 uses a non-streaming response. Measure opening and reading separately.
        if context:
            payload = json.loads(req.data)
            payload["options"]["num_ctx"] = int(context)
            req.data = json.dumps(payload).encode()
        response = timed("http_open", open_url, req, *args, **kwargs)

        class TimedResponse:
            def __enter__(self):
                response.__enter__()
                return self

            def __exit__(self, *exc):
                return response.__exit__(*exc)

            def read(self, *args, **kwargs):
                return timed("http_read", response.read, *args, **kwargs)

        return TimedResponse()

    with patch.object(subprocess, "run", docker), patch.object(urllib.request, "urlopen", request):
        runpy.run_path(str(ROOT / "scripts/agentic_v3.py"), run_name="__main__")


if __name__ == "__main__":
    main()
