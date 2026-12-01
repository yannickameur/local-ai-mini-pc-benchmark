import json
import sys
import urllib.request
from pathlib import Path

model = sys.argv[1]
folder = Path.home() / "aido-benchmarks"

def tool(name, description, properties):
    return {
        "type": "function",
        "function": {
            "name": name,
            "description": description,
            "parameters": {
                "type": "object",
                "properties": properties,
                "required": list(properties),
                "additionalProperties": False
            }
        }
    }

tools = [
    tool("read_file", "Read a project file", {
        "path": {"type": "string"}
    }),
    tool("search_code", "Search for a symbol in the project", {
        "query": {"type": "string"}
    }),
    tool("run_tests", "Run tests in a project directory", {
        "path": {"type": "string"}
    }),
    tool("git_status", "Show working tree status", {}),
    tool("list_files", "List files in a directory", {
        "path": {"type": "string"}
    })
]

cases = [
    ("Read src/main.py.",
     "read_file", {"path": "src/main.py"}),
    ("Find references to TaskQueue.",
     "search_code", {"query": "TaskQueue"}),
    ("Run tests in tests/unit.",
     "run_tests", {"path": "tests/unit"}),
    ("Show the current Git working tree status.",
     "git_status", {}),
    ("List files in src/components.",
     "list_files", {"path": "src/components"})
]

results = []

for index, (prompt, expected, arguments) in enumerate(cases, 1):
    payload = {
        "model": model,
        "messages": [
            {
                "role": "system",
                "content": (
                    "You are a coding agent. "
                    "Call exactly one appropriate tool. "
                    "Do not explain or simulate the result."
                )
            },
            {"role": "user", "content": prompt}
        ],
        "tools": tools,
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
        "http://127.0.0.1:11434/api/chat",
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"}
    )

    try:
        with urllib.request.urlopen(request, timeout=300) as r:
            result = json.load(r)

        message = result.get("message", {})
        calls = message.get("tool_calls", [])

        passed = (
            len(calls) == 1
            and calls[0]["function"]["name"] == expected
            and calls[0]["function"]["arguments"] == arguments
        )

        entry = {
            "test": index,
            "prompt": prompt,
            "expected_tool": expected,
            "expected_arguments": arguments,
            "passed": passed,
            "result": result
        }

    except Exception as error:
        passed = False
        entry = {
            "test": index,
            "passed": False,
            "error": str(error)
        }

    results.append(entry)
    print(f"Test {index}: {'PASS' if passed else 'FAIL'}",
          flush=True)

score = sum(r["passed"] for r in results)
print(f"\nSCORE: {score}/{len(cases)}")

name = model.replace(":", "-").replace("/", "-")
output = folder / f"{name}-toolcalling.json"
output.write_text(json.dumps(results, indent=2))
print(f"Results: {output}")
