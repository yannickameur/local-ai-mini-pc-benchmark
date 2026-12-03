"""Replay the published Tool Calling and Agentic V1 fixtures."""
import ast
import os
from pathlib import Path
import sys
import tempfile

from isolated_python import run_tests


def replay(family):
    filename = {"Tool Calling": "toolcalling.py", "Agentic V1": "agentic.py"}[family]
    path = Path(__file__).parent / "historical" / filename
    tree = ast.parse(path.read_text(), filename=str(path))
    with tempfile.TemporaryDirectory(prefix="v1-project-") as work:
        replacements = {
            "folder": "folder = Path(os.environ['BENCH_OUTPUT_DIR'])",
            "root": "root = Path(work)",
            "run_tests": "def run_tests(): return isolated_tests(root, 'test_invoice.py')",
        }
        seen = set()
        for i, node in enumerate(tree.body):
            if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
                name = node.targets[0].id
            elif isinstance(node, ast.FunctionDef):
                name = node.name
            else:
                continue
            if name in replacements:
                tree.body[i] = ast.copy_location(ast.parse(replacements[name]).body[0], node)
                seen.add(name)
        required = {"folder", "root", "run_tests"} if family == "Agentic V1" else {"folder"}
        if seen != required:
            raise RuntimeError("Historical fixture structure changed")
        if family == "Agentic V1":
            # Remove the temporary host path from the published report.
            ast_nodes = ast.walk(tree)
            for node in ast_nodes:
                if isinstance(node, ast.Dict):
                    for i, key in enumerate(node.keys):
                        if isinstance(key, ast.Constant) and key.value == "project":
                            node.values[i] = ast.Constant("invoice")
        endpoint = os.environ.get("OLLAMA_BENCH_URL", "http://127.0.0.1:11434")
        if not endpoint.startswith("http://127.0.0.1:") or not endpoint.rsplit(":", 1)[-1].isdigit():
            raise ValueError("A local loopback Ollama endpoint is required")
        context = os.environ.get("OLLAMA_BENCH_CONTEXT")
        for node in ast.walk(tree):
            if context and isinstance(node, ast.Dict):
                for i, key in enumerate(node.keys):
                    if isinstance(key, ast.Constant) and key.value == "num_ctx":
                        node.values[i] = ast.Constant(int(context))
            if isinstance(node, ast.Constant) and node.value == "http://127.0.0.1:11434/api/chat":
                node.value = endpoint + "/api/chat"
        sys.argv = [sys.argv[0], sys.argv[2]]
        namespace = {"os": os, "work": work, "isolated_tests": run_tests}
        exec(compile(ast.fix_missing_locations(tree), str(path), "exec"), namespace)


if __name__ == "__main__":
    replay(sys.argv[1])
