import json
import sys
import urllib.request
from pathlib import Path

model = sys.argv[1]
folder = Path.home() / "aido-benchmarks"

payload = {
    "model": model,
    "prompt": (folder / "bugfix-prompt.txt").read_text(),
    "stream": False,
    "think": False,
    "options": {
        "num_ctx": 32768,
        "num_predict": 2048,
        "temperature": 0,
        "seed": 42
    }
}

request = urllib.request.Request(
    "http://127.0.0.1:11434/api/generate",
    data=json.dumps(payload).encode(),
    headers={"Content-Type": "application/json"}
)

with urllib.request.urlopen(request, timeout=600) as response:
    result = json.load(response)

name = model.replace(":", "-").replace("/", "-")

(folder / f"{name}-result.json").write_text(
    json.dumps(result, indent=2, ensure_ascii=False)
)

print(result.get("response", ""))
print("\n--- METRICS ---")

for key in [
    "done_reason",
    "total_duration",
    "load_duration",
    "prompt_eval_count",
    "prompt_eval_duration",
    "eval_count",
    "eval_duration"
]:
    value = result.get(key)
    if key.endswith("_duration") and value is not None:
        value = round(value / 1e9, 3)
    print(f"{key}: {value}")

for prefix in ["prompt_eval", "eval"]:
    count = result.get(f"{prefix}_count", 0)
    duration = result.get(f"{prefix}_duration", 0)
    if duration:
        print(f"{prefix}_rate: {count / (duration / 1e9):.2f} t/s")
