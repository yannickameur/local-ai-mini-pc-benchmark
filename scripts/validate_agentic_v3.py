"""Revalidate a completed V3 report without sharing hidden tests with the agent."""
import ast
import hashlib
from pathlib import Path
import tempfile

from isolated_python import run_tests


def public_signatures(source):
    tree = ast.parse(source)
    signatures = {}
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and not node.name.startswith("_"):
            signatures[node.name] = ast.dump(node.args, include_attributes=False)
    return signatures


def validate(report, script):
    wanted = {"SOURCES", "TESTS", "HIDDEN"}
    values = {}
    for node in ast.parse(script.read_text()).body:
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
            name = node.targets[0].id
            if name in wanted:
                values[name] = ast.literal_eval(node.value)
    sources = report["final_sources"]
    baseline = values["SOURCES"]
    if set(sources) != set(baseline):
        raise ValueError("V3 report source paths differ from the original fixture")
    changes = []
    signatures = True
    for name in baseline:
        if baseline[name] != sources[name]:
            changes.append(name)
        signatures &= public_signatures(baseline[name]) == public_signatures(sources[name])
    with tempfile.TemporaryDirectory(prefix="v3-verify-") as directory:
        root = Path(directory)
        for name, content in sources.items():
            (root / name).write_text(content)
        visible = root / "test_shop.py"
        hidden = root / "test_hidden.py"
        visible.write_text(values["TESTS"])
        visible_result = run_tests(root, visible.name)
        hidden.write_text(values["HIDDEN"])
        hidden_result = run_tests(root, hidden.name)
        expected = {visible: values["TESTS"], hidden: values["HIDDEN"]}
        integrity = all(path.read_text() == content for path, content in expected.items())
        hashes = {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in expected}
    return {"changed_sources": changes, "public_function_signatures_match": signatures,
            "test_fixtures_unchanged": integrity, "test_sha256": hashes,
            "visible": visible_result, "hidden": hidden_result}
