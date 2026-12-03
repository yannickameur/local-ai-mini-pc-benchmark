"""Validate declarative submissions without importing or executing them."""
import argparse
import json
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys
from urllib.parse import urlsplit

from jsonschema import Draft202012Validator, FormatChecker
from referencing import Registry, Resource

ROOT = Path(__file__).resolve().parents[1]
COLLECTIONS = {"machines": "machine", "models": "model", "artifacts": "artifact", "campaigns": "campaign"}
PRIVATE = re.compile(
    r"(?i)(?:\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b|\b(?:10\.\d+|192\.168|172\.(?:1[6-9]|2\d|3[01]))\.\d+\.\d+\b"
    r"|/(?:home|Users)/[\w.-]+|\b(?:gh[pousr]_|github_pat_|sk-(?:proj-)?)\w[\w-]{15,}"
    r"|-----BEGIN [A-Z ]*PRIVATE KEY-----|\b(?:hostname|serial_number|session_name|private_email)\s*[:=]"
    r"|[\"'](?:hostname|serial_number|session_name|private_email)[\"']\s*:)"
)
EVIDENCE_TYPES = {".json", ".jsonl", ".ndjson", ".log", ".txt", ".csv", ".md"}
REPOSITORY = "https://github.com/yannickameur/local-ai-mini-pc-benchmark"


def pairs(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError(f"duplicate JSON key {key!r}")
        result[key] = value
    return result


def nonfinite(value):
    raise ValueError(f"non-finite JSON value {value}")


def read(path):
    try:
        if path.stat().st_size > 8_000_000:
            raise ValueError("file exceeds 8 MB")
        return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=pairs, parse_constant=nonfinite)
    except (OSError, ValueError) as error:
        raise ValueError(f"{path}: {error}") from error


def link(root, value):
    path = PurePosixPath(value)
    if path.is_absolute() or ".." in path.parts or path.as_posix() != value or "\\" in value:
        raise ValueError(f"unsafe repository path {value!r}")
    actual = root / path
    if not actual.is_file() or not actual.resolve().is_relative_to(root.resolve()) or any(
        p.is_symlink() for p in (actual, *actual.parents) if p != root and p.is_relative_to(root)
    ):
        raise ValueError(f"missing or unsafe repository file {value!r}")
    return actual


def web_links(item):
    if isinstance(item, dict):
        for value in item.values():
            yield from web_links(value)
    elif isinstance(item, list):
        for value in item:
            yield from web_links(value)
    elif isinstance(item, str) and item.startswith("https://"):
        url = urlsplit(item)
        if url.hostname in {None, "localhost"} or url.username or url.password or url.query:
            raise ValueError(f"use a public HTTPS link without credentials or query parameters: {item}")
        yield item


def catalog(root, *, example=False, trusted=ROOT):
    schemas = [read(path) for path in (trusted / "schemas/v1").glob("*.json")]
    registry = Registry().with_resources((s["$id"], Resource.from_contents(s)) for s in schemas)
    validators = {s["$id"].rsplit("/", 1)[-1][:-5]: Draft202012Validator(
        s, registry=registry, format_checker=FormatChecker()) for s in schemas}

    def checked(path, kind, scan=True):
        item = read(path)
        error = next(validators[kind].iter_errors(item), None)
        if error:
            field = ".".join(map(str, error.absolute_path)) or "document"
            raise ValueError(f"{path.relative_to(root)}: {field}: {error.message}")
        if scan and PRIVATE.search(path.read_text()):
            raise ValueError(f"{path.relative_to(root)}: possible secret or personal identifier")
        list(web_links(item))
        return item

    data = root / "data"
    trust = checked(data / "trust.json", "trust")
    items = {}
    for name, kind in COLLECTIONS.items():
        paths = sorted((data / name).glob("*.json"))
        if example:
            paths += sorted((root / "examples/community" / name).glob("*.json"))
        items[name] = {}
        for path in paths:
            record = checked(link(root, path.relative_to(root).as_posix()), kind)
            key = record["id"]
            if path.stem != key or key in items[name]:
                raise ValueError(f"{path}: duplicate ID or ID does not match filename")
            items[name][key] = record
    machines, models, artifacts, campaigns = (items[name] for name in COLLECTIONS)
    benchmarks = read(trusted / "data/benchmarks.json")
    seen_artifacts = set()
    for model in models.values():
        if model.get("active_parameters") and model.get("parameters") and model["active_parameters"] > model["parameters"]:
            raise ValueError(f"{model['id']}: active parameters exceed total parameters")
    for artifact in artifacts.values():
        digest = artifact["digest"]
        key = (artifact["digest_kind"], digest)
        if artifact["model"] not in models or bool(digest) != bool(artifact["digest_kind"]) or digest and key in seen_artifacts:
            raise ValueError(f"{artifact['id']}: unknown model, incomplete digest or duplicate artifact")
        seen_artifacts.add(key)
    for machine in machines.values():
        if "image" in machine:
            link(root, machine["image"])
        price = machine.get("price", {})
        if price.get("provenance") == "documented" and not price.get("evidence"):
            raise ValueError(f"{machine['id']}: documented price requires evidence")
        for value in price.get("evidence", []):
            evidence_file(root, value)

    runs = {}
    for campaign in campaigns.values():
        key = campaign["id"]
        reference = key in trust["reference"]
        expected = {"origin": "maintainer" if reference else "community",
                    "technical": "pending", "reproduction": "not_independently_reproduced"}
        if campaign["provenance"] != expected:
            raise ValueError(f"{key}: trust statuses cannot be self-assigned")
        if campaign.get("example", False) != (key.startswith("example-") and example):
            raise ValueError(f"{key}: examples belong in examples/community")
        if key.startswith("example-") and not example:
            raise ValueError(f"{key}: example in public data")
        if campaign["machine"] not in machines or campaign["protocol"] != "v1":
            raise ValueError(f"{key}: unknown machine or protocol")
        if not campaign.get("measured_by"):
            raise ValueError(f"{key}: measurement author is required for every campaign")
        if not reference and not all(campaign[field] for field in ("executed_on", "benchmark_commit")):
            raise ValueError(f"{key}: community campaign needs a date and benchmark commit")
        if campaign.get("pull_request") and not re.fullmatch(re.escape(REPOSITORY) + r"/pull/[1-9]\d*", campaign["pull_request"]):
            raise ValueError(f"{key}: expected a pull request URL in this repository")
        identities = set()
        for value in campaign["evidence"]:
            campaign_evidence(root, campaign, value, reference)
        for run in campaign["runs"]:
            run_id = run["id"]
            try:
                benchmark = benchmarks[run["benchmark"]]
                artifact = artifacts[run["artifact"]]
            except KeyError as error:
                raise ValueError(f"{run_id}: unknown benchmark or artifact {error}") from error
            identity = (run["artifact"], run["benchmark"], json.dumps(run["configuration"], sort_keys=True), run["repetition"])
            if run_id in runs or identity in identities:
                raise ValueError(f"{run_id}: duplicate run ID or repeated configuration index")
            runs[run_id] = run
            identities.add(identity)
            if run["contribution"] != key or run["machine"] != campaign["machine"] or run["model"] != artifact["model"]:
                raise ValueError(f"{run_id}: inconsistent campaign, machine or model reference")
            executed = run["execution"] != "not_run"
            if executed and not run["evidence"]:
                raise ValueError(f"{run_id}: attempted run needs evidence")
            if executed and not reference and (not run["started_at"] or run["duration_seconds"] is None or
                                                not artifact["digest"] or not (run["configuration"]["context_tokens"] or
                                                    run["configuration"].get("requested_context_tokens"))):
                raise ValueError(f"{run_id}: attempted community run needs time, duration, digest and context")
            if not executed and (run["duration_seconds"] is not None or run["started_at"] or run.get("metrics") or
                                 run["functional"] != "not_evaluated"):
                raise ValueError(f"{run_id}: not_run cannot contain measured values")
            for value in run["evidence"]:
                campaign_evidence(root, campaign, value, reference)
            validate_score(run, benchmark)
            metrics = run.get("metrics", {})
            for smaller, larger in (("cached_tokens", "input_tokens"), ("reasoning_tokens", "generated_tokens")):
                if metrics.get(smaller) is not None and metrics.get(larger) is not None and metrics[smaller] > metrics[larger]:
                    raise ValueError(f"{run_id}: {smaller} exceeds {larger}")
            for metric, definition in (("system_peak_bytes", "system_memory_definition"),
                                       ("available_min_bytes", "available_memory_definition"),
                                       ("gpu_shared_peak_bytes", "gpu_memory_definition")):
                if metrics.get(metric) is not None and definition not in metrics:
                    raise ValueError(f"{run_id}: {metric} requires {definition}")

    if not set(trust["reference"]) <= campaigns.keys():
        raise ValueError("trust registry refers to missing reference campaigns")
    seen = set()
    for attestation in trust["reproductions"]:
        verify_attestation(root, campaigns, runs, attestation)
        if attestation["run"] in seen:
            raise ValueError("duplicate reproduction attestation")
        seen.add(attestation["run"])
    return dict(**items, benchmarks=benchmarks, trust=trust)


def evidence_file(root, value):
    path = link(root, value)
    if path.suffix not in EVIDENCE_TYPES or path.stat().st_size > 8_000_000:
        raise ValueError(f"{value}: expected a text evidence file up to 8 MB")
    if PRIVATE.search(path.read_text(encoding="utf-8")):
        raise ValueError(f"{value}: possible secret or personal identifier")


def campaign_evidence(root, campaign, value, reference):
    if not reference:
        folder = "examples/community" if campaign.get("example") else "data"
        prefix = f"{folder}/evidence/{campaign['id']}/"
        if not value.startswith(prefix):
            raise ValueError(f"{value}: evidence must be under {prefix}")
        evidence_file(root, value)
    else:
        link(root, value)


def validate_score(run, benchmark):
    score, functional = run["score"], run["functional"]
    key = run["id"]
    if score is None:
        if functional != "not_evaluated":
            raise ValueError(f"{key}: evaluated result requires a measured score")
        return
    if functional == "not_evaluated" or run["execution"] == "not_run":
        raise ValueError(f"{key}: unevaluated result cannot have a score")
    expected = benchmark.get("hidden_total")
    if (score["total"] != benchmark["score_total"] or score["passed"] > score["total"] or
        ("hidden_total" in score) != ("hidden_passed" in score) or
        ("hidden_total" in score and (score["hidden_total"] != expected or score["hidden_passed"] > expected))):
        raise ValueError(f"{key}: score is incompatible with its benchmark suite")
    points = score["passed"] + score.get("hidden_passed", 0)
    total = score["total"] + score.get("hidden_total", 0)
    if functional == "passed" and (points != total or run["execution"] != "completed" or
                                   (expected and "hidden_total" not in score)):
        raise ValueError(f"{key}: passed requires a completed run with full score")
    if functional == "partially_passed" and not 0 < points <= total:
        raise ValueError(f"{key}: partial result requires measured points")


def verify_attestation(root, campaigns, runs, item):
    original = runs.get(item["run"])
    reproduced = runs.get(item["reproduction_run"])
    base = campaigns.get(item["campaign"])
    other = campaigns.get(item["reproduction_campaign"])
    verifier = item["verifier"].lower()
    if (not all((base, other, original, reproduced, item["evidence"])) or base == other or
        original["contribution"] != base["id"] or reproduced["contribution"] != other["id"] or
        original["execution"] != "completed" or reproduced["execution"] != "completed" or
        not original["score"] or not reproduced["score"] or
        (original["benchmark"], original["artifact"]) != (reproduced["benchmark"], reproduced["artifact"]) or
        verifier != (other["measured_by"] or "").lower() or
        verifier in {(base["measured_by"] or "").lower(), base["contributor"].lower()} or
        base.get("example") or other.get("example") or
        (other["executed_on"] and item["date"] < other["executed_on"]) or
        not set(item["evidence"]).intersection(other["evidence"] + reproduced["evidence"])):
        raise ValueError("invalid independent reproduction attestation")
    for value in item["evidence"]:
        evidence_file(root, value)


def validate_pr(root, base, head):
    changed = subprocess.check_output(
        ["git", "-C", str(root), "diff", "--name-only", "-z", base, head], text=True
    ).split("\0")
    protected = ("data/trust.json", "data/benchmarks.json", "schemas/", ".github/")
    if any(path.startswith(protected) for path in changed if path):
        raise ValueError("contribution changes protected trust, workflow or schema files")
    original = catalog(ROOT)
    refs = original["trust"]["reference"]
    protected_paths = set()
    for key in refs:
        campaign = original["campaigns"][key]
        protected_paths.add(f"data/campaigns/{key}.json")
        protected_paths.add(f"data/machines/{campaign['machine']}.json")
        protected_paths.update(campaign["evidence"])
        for run in campaign["runs"]:
            protected_paths.update(run["evidence"])
            protected_paths.add(f"data/models/{run['model']}.json")
            protected_paths.add(f"data/artifacts/{run['artifact']}.json")
    if protected_paths.intersection(changed):
        raise ValueError("contribution changes project reference data or evidence")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--examples", action="store_true")
    parser.add_argument("--pr", nargs=3, metavar=("GIT_DIR", "BASE", "HEAD"))
    args = parser.parse_args()
    try:
        if args.pr:
            validate_pr(Path(args.pr[0]), *args.pr[1:])
        result = catalog(args.root.resolve(), example=args.examples)
    except (ValueError, KeyError, OSError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"Validation failed: {error}\n")
    print(f"Validated {len(result['campaigns'])} campaigns, {len(result['machines'])} machines and "
          f"{len(result['artifacts'])} artifacts")


if __name__ == "__main__":
    main()
