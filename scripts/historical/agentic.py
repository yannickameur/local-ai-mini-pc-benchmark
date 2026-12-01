import json
import sys
import urllib.request
import subprocess
import tempfile
import time
from pathlib import Path

model = sys.argv[1]
folder = Path.home() / "aido-benchmarks"
name = model.replace(":", "-").replace("/", "-")

root = Path(tempfile.mkdtemp(prefix="aido-agentic-"))

(root / "pricing.py").write_text("""
def subtotal(price, quantity):
    return price + quantity
""".lstrip())

(root / "invoice.py").write_text("""
from pricing import subtotal

def total(price, quantity, vat=0.20):
    return subtotal(price, quantity) * (1 - vat)
""".lstrip())

(root / "test_invoice.py").write_text("""
import unittest
from pricing import subtotal
from invoice import total

class Tests(unittest.TestCase):
    def test_subtotal(self):
        self.assertEqual(subtotal(10, 3), 30)

    def test_zero_quantity(self):
        self.assertEqual(subtotal(10, 0), 0)

    def test_vat(self):
        self.assertAlmostEqual(total(10, 3), 36)

    def test_no_vat(self):
        self.assertAlmostEqual(total(10, 3, 0), 30)

    def test_custom_vat(self):
        self.assertAlmostEqual(total(100, 2, 0.1), 220)

if __name__ == "__main__":
    unittest.main()
""".lstrip())

original_tests = (root / "test_invoice.py").read_bytes()
editable = {"pricing.py", "invoice.py"}
readable = editable | {"test_invoice.py"}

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
    tool("list_files", "List project files", {}),
    tool("read_file", "Read a project file", {
        "path": {"type": "string"}
    }),
    tool("write_file", "Replace a source file", {
        "path": {"type": "string"},
        "content": {"type": "string"}
    }),
    tool("run_tests", "Execute project unit tests", {})
]

def run_tests():
    r = subprocess.run(
        [sys.executable, "-m", "unittest",
         "discover", "-v"],
        cwd=root,
        capture_output=True,
        text=True,
        timeout=15
    )
    return {
        "returncode": r.returncode,
        "output": r.stdout + r.stderr
    }

def execute(name, args):
    if name == "list_files":
        return sorted(readable)

    if name == "read_file":
        path = args["path"]
        if path not in readable:
            raise ValueError("File not allowed")
        return (root / path).read_text()

    if name == "write_file":
        path = args["path"]
        if path not in editable:
            raise ValueError("File not editable")
        (root / path).write_text(args["content"])
        return "File updated"

    if name == "run_tests":
        return run_tests()

    raise ValueError("Unknown tool")

messages = [
    {
        "role": "system",
        "content": (
            "You are an autonomous coding agent. "
            "Explore the project using tools. "
            "Read source files and tests, fix bugs, "
            "and run tests to verify your changes. "
            "Never modify tests. "
            "Only modify source files. "
            "Keep public function signatures. "
            "Stop when all tests pass."
        )
    },
    {
        "role": "user",
        "content": (
            "The invoice calculation is incorrect. "
            "Investigate the project, correct the "
            "implementation and verify your work."
        )
    }
]

trace = []
start = time.monotonic()
initial = run_tests()
print("INITIAL TESTS:", initial, flush=True)

for step in range(1, 16):
    payload = {
        "model": model,
        "messages": messages,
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

    with urllib.request.urlopen(request, timeout=300) as r:
        result = json.load(r)

    message = result["message"]
    calls = message.get("tool_calls", [])
    messages.append(message)

    entry = {
        "step": step,
        "response": result,
        "executions": []
    }
    trace.append(entry)

    print(
        f"STEP {step}: "
        f"{len(calls)} tool call(s)",
        flush=True
    )

    if not calls:
        print(message.get("content", ""), flush=True)
        break

    for call in calls:
        function = call["function"]
        tool_name = function["name"]
        args = function["arguments"]

        print(tool_name, args, flush=True)

        try:
            output = execute(tool_name, args)
        except Exception as e:
            output = {"error": str(e)}

        entry["executions"].append({
            "tool": tool_name,
            "arguments": args,
            "output": output
        })

        messages.append({
            "role": "tool",
            "tool_name": tool_name,
            "content": json.dumps(output)
        })

final = run_tests()

report = {
    "model": model,
    "project": str(root),
    "duration": time.monotonic() - start,
    "steps": len(trace),
    "initial_tests": initial,
    "final_tests": final,
    "tests_unchanged": (
        (root / "test_invoice.py").read_bytes()
        == original_tests
    ),
    "final_sources": {
        p: (root / p).read_text()
        for p in sorted(editable)
    },
    "trace": trace
}

output = folder / f"{name}-agentic.json"
output.write_text(json.dumps(report, indent=2))

print("\nFINAL TESTS:", final)
print("DURATION:", report["duration"])
print("STEPS:", report["steps"])
print("TESTS UNCHANGED:", report["tests_unchanged"])
print("RESULTS:", output)
