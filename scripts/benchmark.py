"""Run existing local benchmarks on Linux and export a contribution bundle."""
import argparse
from datetime import date
import fcntl
import json
import os
from pathlib import Path
import platform
import re
import shutil
import signal
import socket
import subprocess
import sys
import time

from campaign_bmax import attempt, sample
from campaign_macos import save
from normalized_results import campaign, configuration, normalized_run, utc_timestamp
from report_bmax import EVIDENCE, summarize
from validate_contributions import ROOT, PRIVATE, catalog, read

ID = re.compile(r"[a-z0-9][a-z0-9_-]{0,40}")
HANDLE = re.compile(r"[A-Za-z0-9][A-Za-z0-9-]{0,38}")
ARTIFACT_COMMAND = ["docker", "image", "inspect", "python:3.12-slim", "--format", "{{.Id}}"]
VERSION = ["docker", "version", "--format", "{{.Server.Version}}"]


def inventory(args):
    cpu = next((line.split(":", 1)[1].strip() for line in Path("/proc/cpuinfo").read_text().splitlines()
                if line.startswith("model name")), platform.processor() or platform.machine())
    linux = dict(line.split(":", 1) for line in Path("/proc/meminfo").read_text().splitlines())
    machine = dict(schema_version=1, name=args.name, id=args.machine, architecture=platform.machine(),
                   cpu=cpu, gpu=args.gpu, gpu_kind=args.gpu_kind, ram_bytes=int(linux["MemTotal"].split()[0])*1024,
                   os=platform.freedesktop_os_release()["PRETTY_NAME"], kernel=platform.release(),
                   python=platform.python_version(), notes="RAM from Linux MemTotal, not installed DIMM capacity.")
    if shutil.which("docker"):
        version = subprocess.run(VERSION, capture_output=True, text=True, timeout=10)
        if version.returncode == 0:
            machine["docker"] = version.stdout.strip()
    args.file.parent.mkdir(parents=True, exist_ok=True)
    if args.file.exists():
        raise ValueError(f"{args.file} already exists")
    save(args.file, machine)


def redact(text):
    hostname = socket.gethostname()
    if hostname:
        text = re.sub(rf"\b{re.escape(hostname)}\b", "<host>", text, flags=re.I)
    return re.sub(r"/(?:home|Users)/[^\s'\"]+", "/redacted", text)


def evidence(raw, destination, repo_prefix, checkpoint):
    destination.mkdir(parents=True, exist_ok=True)
    paths = []
    for path in sorted(raw.iterdir()):
        if path.suffix not in {".json", ".jsonl", ".ndjson"} or path.name == "run.json":
            continue
        body = redact(path.read_text())
        if PRIVATE.search(body):
            raise ValueError(f"{path.name}: review and remove possible personal data before export")
        (destination / path.name).write_text(body)
        paths.append(f"{repo_prefix}/{path.name}")
    log = raw / "runner.log"
    source = "\n".join(line for line in log.read_text(errors="replace").splitlines() if EVIDENCE.search(line)) if log.exists() else ""
    if source:
        public = redact(source)
        if PRIVATE.search(public):
            raise ValueError("runner evidence needs manual redaction")
        (destination / "runner-evidence.log").write_text(public+"\n")
        paths.append(f"{repo_prefix}/runner-evidence.log")
    published = {field: checkpoint[field] for field in ("status", "started_at", "seconds") if field in checkpoint}
    if "reason" in checkpoint:
        published["reason"] = redact(checkpoint["reason"])
        if PRIVATE.search(published["reason"]):
            raise ValueError("stop reason needs manual redaction")
    save(destination / "attempt.json", published)
    return [f"{repo_prefix}/attempt.json", *paths], source


def plan(args, values, config):
    for artifact in args.models:
        if artifact not in values["artifacts"]:
            raise ValueError(f"unknown artifact {artifact}; add data/artifacts/{artifact}.json")
        item = values["artifacts"][artifact]
        if item["digest_kind"] != "ollama_manifest_sha256" or not item["digest"]:
            raise ValueError(f"{artifact}: this launcher verifies an Ollama manifest SHA-256")
        for benchmark in args.benchmarks:
            family = values["benchmarks"].get(benchmark, {}).get("family")
            if not family:
                raise ValueError(f"{benchmark}: unknown or archive-only benchmark")
            for rep in range(1, args.repeat+1):
                key = f"{artifact}-{benchmark}-r{rep}"
                if len(f"{args.contribution}-{key}") > 90:
                    raise ValueError("combined campaign, artifact and benchmark IDs exceed 90 characters")
                yield dict(id=key, model=item["identifier"], expected_digest=item["digest"], family=family,
                           context=config["context_tokens"], cache=config["kv_k"], backend=config["backend"],
                           flash_attention=config["flash_attention"], artifact=artifact,
                           benchmark=benchmark, repetition=rep)


def measured_config(declared, checkpoint, row, runner_log):
    proof = dict(declared)
    proof["version"] = checkpoint.get("engine_version")
    layers = row.get("offloaded_layers")
    proof["backend"] = ("Vulkan" if layers and int(layers[0]) > 0 and "Vulkan0" in runner_log
                        else "CPU" if layers and int(layers[0]) == 0 else None)
    proof["requested_context_tokens"] = declared["context_tokens"]
    contexts = re.findall(r"\bn_ctx\s*=\s*(\d+)", runner_log)
    proof["context_tokens"] = int(contexts[-1]) if contexts else None
    proof["flash_attention"] = None if row["flash"] is None else row["flash"] == "enabled"
    proof["kv_k"], proof["kv_v"] = row["k_type"], row["v_type"]
    proof["timing"] = "task_wall_including_load" if "wall_seconds" in row else "attempt_wall"
    family = checkpoint["family"]
    proof["reasoning"] = "model_default" if family == "LRU" else "disabled"
    if family in {"BugFix", "Tool Calling", "Agentic V1", "Agentic V2", "Agentic V3"}:
        proof.update(seed=42, temperature=0, max_generated_tokens=2048)
    return proof


def execute(args):
    if not ID.fullmatch(args.contribution) or args.contribution.startswith("example-"):
        raise ValueError("invalid contribution ID; choose a unique short lowercase ID")
    if not HANDLE.fullmatch(args.contributor) or not HANDLE.fullmatch(args.measured_by):
        raise ValueError("expected public GitHub handles")
    if args.repeat < 1 or len(set(args.models)) != len(args.models) or len(set(args.benchmarks)) != len(args.benchmarks):
        raise ValueError("repeat count must be positive and selections must be unique")
    values = catalog(ROOT)
    if args.machine not in values["machines"]:
        raise ValueError("add the machine inventory to data/machines first")
    if args.contribution in values["campaigns"]:
        raise ValueError("use a new contribution ID; published campaigns are immutable through the runner")
    cfg = configuration(backend=args.backend, context_tokens=args.context, kv_k=args.cache, kv_v=args.cache,
                        flash_attention=args.flash, load="cold_runner")
    entries = list(plan(args, values, cfg))
    if len(entries) > 1000:
        raise ValueError("at most 1000 attempts per campaign")
    if args.plan_only:
        print(json.dumps(entries, indent=2))
        return
    if not args.store.is_dir():
        raise ValueError("provide an existing dedicated Ollama model store")
    if not (1024 <= args.min_available_mib and 1 <= args.swap_out_mib and 20 <= args.max_temperature_c <= 100):
        raise ValueError("invalid guard thresholds")
    if not any(value is not None for value in sample()["temperature_millic"].values()):
        print("No supported Linux temperature sensor detected; thermal guard unavailable", file=sys.stderr)
    cfg["docker_image"] = subprocess.check_output(ARTIFACT_COMMAND, text=True, timeout=15).strip()
    commit = subprocess.check_output(["git","-C",str(ROOT),"rev-parse","HEAD"],text=True).strip()
    result = campaign(args.contribution, args.machine, args.contributor, args.measured_by,
                      date.today().isoformat(), commit, notes=f"Requested {args.backend}, cache {args.cache}; "
                      f"guards: {args.min_available_mib} MiB available, {args.swap_out_mib} MiB swap-outs, "
                      f"{args.max_temperature_c} °C, 5% PSI full avg10.")
    args.limits = {k: getattr(args, k) for k in ("min_available_mib", "swap_out_mib", "max_temperature_c")}
    output = args.output.resolve() / args.contribution
    output.mkdir(parents=True, exist_ok=True)
    with (output / ".lock").open("w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        run_plan(args, values, output, entries, cfg, result)


def run_plan(args, values, output, entries, cfg, result):
    raw_root = output / "raw"
    bundle = output / "bundle/data"
    manifests = bundle / "campaigns"
    manifests.mkdir(parents=True, exist_ok=True)
    manifest = manifests / f"{args.contribution}.json"
    plan_path = output / "plan.json"
    frozen = dict(entries=entries, config=cfg, campaign={k:v for k,v in result.items() if k not in {"executed_on","runs"}},
                  limits=args.limits)
    if plan_path.exists():
        if read(plan_path) != frozen:
            raise ValueError("resume requires the original configuration, benchmark commit and selection")
    else:
        save(plan_path, frozen)
    if manifest.exists():
        result = read(manifest)
    results = {row["id"]:row for row in result["runs"]}
    for entry in entries:
        run_id = f"{args.contribution}-{entry['id']}"
        if run_id in results and results[run_id]["execution"] != "not_run":
            continue
        raw = raw_root / entry["id"]
        checkpoint = raw / "run.json"
        if checkpoint.exists():
            record = read(checkpoint)
            if record["status"] == "started":
                raw.rename(raw.with_name(f"{raw.name}-interrupted-{time.time_ns()}"))
        if not checkpoint.exists():
            raw.mkdir(parents=True, exist_ok=True)
            record = dict(entry, started_at=utc_timestamp(), status="started")
            save(checkpoint, record)
            started = time.monotonic()
            try:
                record.update(attempt(args, raw, record))
            except KeyboardInterrupt:
                record.update(status="session_interrupted", reason="User or session interrupted the run")
            except (OSError, RuntimeError, StopIteration, subprocess.SubprocessError) as error:
                record.update(status="execution_error", reason=str(error) or type(error).__name__)
            record.setdefault("seconds", time.monotonic()-started)
            save(checkpoint, record)
        prefix = f"data/evidence/{args.contribution}/{entry['id']}"
        paths, runner_log = evidence(raw, bundle.parent / prefix, prefix, record)
        row = summarize(raw, record, runner_log)
        if row.get("qualified") is not None and entry["family"] == "LRU":
            row.update(visible=int(row["qualified"]), visible_total=1)
        if row.get("stop_reason") is None and record.get("reason"):
            row["stop_reason"] = redact(record["reason"])
        artifact = values["artifacts"][entry["artifact"]]
        results[run_id] = normalized_run(args.contribution,args.machine,artifact,entry["benchmark"],
                                         measured_config(cfg,record,row,runner_log),entry["repetition"],row,paths,
                                         page_bytes=os.sysconf("SC_PAGE_SIZE"))
        for pending in entries:
            key = f"{args.contribution}-{pending['id']}"
            if key not in results:
                results[key] = normalized_run(args.contribution,args.machine,values["artifacts"][pending["artifact"]],
                                               pending["benchmark"],cfg,pending["repetition"],
                                               dict(id=pending["id"],status="not_run"),[])
        result["runs"] = list(results.values())
        save(manifest, result)
        print(f"{entry['id']}: {results[run_id]['execution']}",flush=True)
        if record["status"] in {"guard_interrupted","session_interrupted"}:
            break
    print(f"Contribution bundle: {bundle.parent}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    inv = sub.add_parser("inventory")
    inv.add_argument("--machine", required=True)
    inv.add_argument("--name", required=True)
    inv.add_argument("--gpu")
    inv.add_argument("--gpu-kind", choices=["integrated","dedicated","mixed","none","unknown"], default="unknown")
    inv.add_argument("--file", type=Path, required=True)
    run = sub.add_parser("run")
    for field in ("machine", "contributor", "measured-by", "contribution"):
        run.add_argument("--"+field, required=True)
    run.add_argument("--models", nargs="+", required=True, metavar="ARTIFACT")
    run.add_argument("--benchmarks", nargs="+", required=True)
    run.add_argument("--store", type=Path, required=True)
    run.add_argument("--output", type=Path, required=True)
    run.add_argument("--backend", choices=["CPU","Vulkan"], required=True)
    run.add_argument("--context", type=int, default=32768, choices=range(1, 2**31), metavar="TOKENS")
    run.add_argument("--cache", choices=["f16","q8_0","q4_0"], default="f16")
    run.add_argument("--flash", action=argparse.BooleanOptionalAction, default=True)
    run.add_argument("--repeat", type=int, default=1)
    run.add_argument("--min-available-mib", type=int, default=2048)
    run.add_argument("--swap-out-mib", type=int, default=128)
    run.add_argument("--max-temperature-c", type=int, default=90)
    run.add_argument("--shared-port", type=int)
    run.add_argument("--plan-only", action="store_true")
    args = parser.parse_args()
    if sys.platform != "linux" and (args.command == "inventory" or not args.plan_only):
        parser.exit(1, "The guarded launcher currently supports Linux; see the Mac archive and manual contribution format.\n")
    signal.signal(signal.SIGTERM, lambda *_: signal.raise_signal(signal.SIGINT))
    try:
        (inventory if args.command == "inventory" else execute)(args)
    except (ValueError, KeyError, OSError, subprocess.SubprocessError) as error:
        parser.exit(1, f"Benchmark setup/export failed: {error}\n")


if __name__ == "__main__":
    main()
