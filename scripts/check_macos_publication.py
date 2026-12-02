"""Check historical integrity, generated data, links, charts and sensitive patterns."""
import csv
import json
from pathlib import Path
import re
import subprocess
from urllib.parse import unquote

from campaign_macos import MACHINE, ROOT

SENSITIVE = re.compile(
    r"/Users/[^/\s]+/|/(?:private/)?var/folders/|\b(?:10\.\d{1,3}|192\.168|172\.(?:1[6-9]|2\d|3[01]))\.\d{1,3}\.\d{1,3}\b"
    r"|\b(?:gh[pousr]_[A-Za-z0-9]{20,}|sk-[A-Za-z0-9_-]{20,}|github_pat_[A-Za-z0-9_]{20,})\b"
    r"|\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b",
    re.IGNORECASE,
)
MARKDOWN_LINK = re.compile(r"\[[^]]+\]\(([^ )]+)\)")


def main():
    subprocess.run(["git", "diff", "--exit-code", "origin/main", "--", "LICENSE", "prompts", "results",
                    "charts", "scripts/historical", "scripts/agentic_v2.py", "scripts/agentic_v3.py"],
                   cwd=ROOT, check=True)
    summary = json.loads((MACHINE / "results/summary.json").read_text())
    with (MACHINE / "results/runs.csv").open() as stream:
        table = {row["run_id"]: row for row in csv.DictReader(stream)}
    expected = {path.parent.name for path in (MACHINE / "results/data").glob("*/run.json")}
    if set(table) != expected:
        raise ValueError("CSV and raw run sets differ")
    if set(table) != {row["run_id"] for row in summary["runs"]}:
        raise ValueError("CSV and JSON run sets differ")
    for run in summary["runs"]:
        raw = json.loads((MACHINE / "results" / run["link"]).read_text())
        if table[run["run_id"]]["status"] != raw["status"]:
            raise ValueError("Run status changed after the summary was generated")
        for field in ("eval_count", "eval_duration", "prompt_eval_count", "prompt_eval_duration"):
            if run.get(field) != raw.get("metrics", {}).get(field):
                raise ValueError("A published metric differs from the original run")
    for path in MACHINE.rglob("*"):
        if path.suffix in {".json", ".jsonl", ".ndjson", ".csv", ".log"} and path.is_file():
            for line_number, line in enumerate(path.read_text().splitlines(), 1):
                if SENSITIVE.search(line):
                    raise ValueError(f"Sensitive pattern at {path.relative_to(ROOT)}:{line_number}")
            if path.suffix == ".json":
                json.loads(path.read_text())
    docs = [*MACHINE.glob("*.md"), *ROOT.glob("README*.md"), *ROOT.glob("docs/comparison*.md"),
            *(ROOT / "machines/jarvis-bmax-b8a-pro").glob("*.md")]
    for path in docs:
        for link in MARKDOWN_LINK.findall(path.read_text()):
            if "://" in link or link.startswith("#"):
                continue
            target = unquote(link.split("#")[0])
            if not (path.parent / target).exists():
                raise ValueError(f"Missing target in {path.relative_to(ROOT)}: {target}")
    for path in (MACHINE / "charts").glob("*.png"):
        if not path.read_bytes().startswith(b"\x89PNG\r\n\x1a\n") or not path.with_suffix(".svg").is_file():
            raise ValueError(f"Invalid chart: {path.name}")
    print(f"Checked {len(table)} runs and {len(docs)} Markdown pages")


if __name__ == "__main__":
    main()
