"""Measure output format and run generated Python in the restricted Docker fixture."""
import ast
import json
from pathlib import Path
import re
import tempfile

from isolated_python import run_tests

ANOMALIES = {"add_0012", "add_0250", "add_0487"}


def unwrap(source, language):
    blocks = re.fullmatch(r'\s*```(?:' + language + r')?\s*\n(.*?)\n```\s*', source, re.S)
    return blocks.group(1) if blocks else source


def score_context(source):
    strict = source == unwrap(source, "json")
    try:
        records = json.loads(unwrap(source, "json"))
    except ValueError:
        records = None
    formatted = isinstance(records, list) and all(
        isinstance(row, dict) and set(row) == {"function", "bug", "fix"}
        and all(isinstance(value, str) for value in row.values()) for row in records)
    hits = set()
    explicit_expressions = set()
    false_positives = None
    if formatted:
        false_positives = 0
        for row in records:
            name = row["function"]
            bug, fix = (row[key].strip("` ").removeprefix("return ").strip() for key in ("bug", "fix"))
            bug = bug.removesuffix(" instead of a + b")
            if name in ANOMALIES and fix == "a + b" and (bug == "a - b" or "minus instead of plus" in bug.lower()):
                hits.add(name)
                if bug == "a - b":
                    explicit_expressions.add(name)
            else:
                false_positives += 1
    return {"strict_json": strict and formatted, "parsed_schema": formatted,
            "detected": sorted(hits) if formatted else None,
            "missed": sorted(ANOMALIES - hits) if formatted else None,
            "explicit_incorrect_expressions": sorted(explicit_expressions) if formatted else None,
            "false_positives": false_positives}


def score_code(family, original, tests):
    code = unwrap(original, "python")
    result = {"unfenced": code == original, "lines": len(code.splitlines())}
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return dict(result, syntax_valid=False)
    result["syntax_valid"] = True
    with tempfile.TemporaryDirectory(prefix="mac-code-") as directory:
        root = Path(directory)
        if family == "LRU":
            result["within_100_lines"] = result["lines"] <= 100
            (root / "test_generated.py").write_text(code)
            result["model_tests"] = run_tests(root, "test_generated.py")
            result["independent_tests"] = lru_tests(root, tree, tests.parent / "lru_reference.py")
        else:
            (root / "solution.py").write_text(code)
            (root / "test_reference.py").write_text(tests.read_text())
            result["reference_tests"] = run_tests(root, "test_reference.py")
    return result


def lru_tests(root, tree, fixture):
    for node in tree.body:
        if not isinstance(node, ast.ClassDef):
            continue
        methods = {method.name for method in node.body if isinstance(method, ast.FunctionDef)}
        put = next((name for name in ("put", "set", "__setitem__") if name in methods), None)
        if "get" in methods and put:
            (root / "candidate.py").write_text(
                f"from test_generated import {node.name} as Cache\n"
                f"def put(cache, key, value): return cache.{put}(key, value)\n")
            (root / "test_reference.py").write_text(fixture.read_text())
            return run_tests(root, "test_reference.py")
    return {"status": "no_conventional_cache_api"}
