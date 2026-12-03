"""Rebuild v1 reference views from original evidence; preserve the archives."""
import csv
import json
from datetime import datetime, timezone
import re

from campaign_macos import ROOT, save
from normalized_results import campaign, configuration, normalized_run
from validate_contributions import read

DATA = ROOT / "data"
BMAX = ROOT / "machines/bmax-b8a-pro/final"
MAC = ROOT / "machines/macbook-air-m2-24gb/advanced/final/results"
SEED = (
    ("qwen-35-4b", "Qwen 3.5 4B", "Qwen", "Qwen/Qwen3.5-4B", ["text", "image"]),
    ("gemma-4-26b", "Gemma 4 26B-A4B", "Google", "google/gemma-4-26B-A4B-it", ["text", "image", "audio"]),
    ("lfm-25-24b", "LFM 2.5 24B", "Liquid AI", "LiquidAI/LFM2.5-24B-A2B", ["text"]),
    ("lfm-25-8b", "LFM 2.5 8B", "Liquid AI", "LiquidAI/LFM2.5-8B-A1B", ["text"]),
    ("lfm-3-17b", "LFM 3 1.7B", "Liquid AI", "LiquidAI/LFM3-1.7B", ["text"]),
    ("inkling-2-mini", "Inkling 2 Mini", "Thinking Machines Lab", "thinkingmachines/Inkling-2-Mini", ["text"]),
    ("devstral-small-2", "Devstral Small 2 24B", "Mistral AI", "mistralai/Devstral-Small-2-24B-Instruct-2512", ["text"]),
    ("muse-glimmer", "Muse Glimmer 30B", "Meta", "meta-models/Muse-Glimmer-30B", ["text"]),
    ("nanbeige-43", "Nanbeige 4.3 33B", "Nanbeige LLM Lab", "Nanbeige/Nanbeige4.3-33B", ["text"]),
)
# Publisher's Hugging Face model API totals; active MoE counts are rounded on publisher cards.
MODEL_METADATA = {
    "qwen-35-4b": ("qwen3_5", 4659865088, None, "Apache-2.0"),
    "gemma-4-26b": ("gemma4", 25805936206, 3800000000, "Apache-2.0"),
    "lfm-25-24b": ("lfm2_moe", 23971585280, 2000000000, "LFM Open Model License 1.0"),
    "lfm-25-8b": ("lfm2_moe", 8467856832, 1500000000, "LFM Open Model License 1.0"),
    "lfm-3-17b": ("lfm3", 1728801536, None, "LFM Open Model License 1.0"),
    "inkling-2-mini": ("inkling2_loop", 26388646440, None, "Apache-2.0"),
    "devstral-small-2": ("mistral3", 24011361280, None, "Apache-2.0"),
    "muse-glimmer": ("muse_glimmer", 29776626688, None, "Apache-2.0"),
    "nanbeige-43": ("llama", 33118977024, None, "Apache-2.0"),
}
ALIASES = dict(zip(("qwen3.5:4b", "gemma4:26b-a4b", "lfm2.5:24b", "lfm2.5:8b", "lfm3:1.7b",
                    "inkling2-mini-iq4-nl:latest"), (row[0] for row in SEED)))
ARCHIVE_ALIASES = ALIASES | {
    "devstral-small-2:24b":"devstral-small-2", "muse-glimmer:30b":"muse-glimmer",
    "hf.co/axteam/Nanbeige4.3-33B-GGUF:Q4_K_M":"nanbeige-43",
}
SOURCE = {"inkling2-mini-iq4-nl:latest": "https://huggingface.co/prithivMLmods/Inkling-2-Mini-GGUF/blob/main/Inkling-2-Mini.IQ4_NL.gguf"}


def write(collection, value):
    save(DATA / collection / f"{value['id']}.json", value)
    return value


def relative(path):
    return path.relative_to(ROOT).as_posix()


def model_catalog():
    readme = (ROOT / "README.en.md").read_text()
    for key, name, publisher, hub, modalities in SEED:
        url = f"https://huggingface.co/{hub}" if hub else "https://www.liquid.ai/models"
        logo_url = "https://www.liquid.ai/models" if key == "lfm-25-24b" else url
        logo = re.search(rf'<a href="{re.escape(logo_url)}"><img src="([^"]+)"', readme)
        arch, total, active, license_ = MODEL_METADATA[key]
        write("models", dict(schema_version=1, id=key, name=name, publisher=publisher, url=url,
                             version=name.removeprefix(publisher+" "), parameters=total, architecture=arch,
                             license=license_, modalities=modalities,
                             **({"active_parameters":active} if active else {}),
                             **({"logo": logo[1]} if logo else {})))


def artifact(key, model, name, format_, digest=None, quantization=None, size=None, source=None, **extra):
    return write("artifacts", dict(schema_version=1, id=key, model=model, identifier=name, format=format_,
                                   digest=digest, digest_kind="ollama_manifest_sha256" if digest else None,
                                   quantization=quantization, size_bytes=size, source=source, **extra))


def run_time(directory):
    memory = directory / "memory.jsonl"
    if memory.is_file():
        with memory.open() as stream:
            seconds = json.loads(next(stream))["seconds"]
        return datetime.fromtimestamp(seconds, timezone.utc).isoformat()
    return None


def main():
    model_catalog()
    benchmarks = {row["family"]: key for key, row in read(DATA / "benchmarks.json").items() if row["family"]}
    inventory = read(BMAX / "inventory.json")
    mac_inventory = read(ROOT / "machines/macbook-air-m2-24gb/hardware.json")
    write("machines", dict(schema_version=1, id="bmax", name="BMAX", architecture="x86_64", cpu="AMD Ryzen 7 8745HS",
                           gpu="AMD Radeon 780M", gpu_kind="integrated", ram_bytes=inventory["physical_memory_bytes"],
                           os=inventory["ubuntu"], kernel=inventory["kernel"], docker=inventory["docker"], python=inventory["python"],
                           image="docs/images/bmax-b8a-pro.svg", notes="Founding challenge: stated budget under €400. Purchase amount and receipt unavailable."))
    write("machines", dict(schema_version=1, id="mac-m2", name="MacBook Air M2", architecture="arm64", cpu="Apple M2",
                           gpu="Apple M2 10-core", gpu_kind="integrated", ram_bytes=mac_inventory["memory_bytes"],
                           os="macOS "+mac_inventory["macos"], kernel=mac_inventory["kernel"], docker=mac_inventory["docker_server"],
                           python=mac_inventory["python"], image="docs/images/macbook-air-m2.svg"))
    artifacts = {}
    for item in inventory["installed_models"] + inventory["campaign_imports"]:
        name = item["name"]
        model = ALIASES[name]
        url = SOURCE.get(name, "https://ollama.com/library/"+name)
        template = next((layer["digest"].removeprefix("sha256:") for layer in item["layers"]
                         if layer["mediaType"] == "application/vnd.ollama.image.template"), None)
        artifacts[name] = artifact(model+"-gguf", model, name, item["format"], item["digest"],
                                   item["quantization"], item["bytes"], url,
                                   **({"template_sha256":template} if template else {}))
    mac_gemma = read(MAC / "final-gemma-2048/model.json")["artifact"]
    artifacts["gemma-mac"] = artifact("gemma-4-26b-mac", "gemma-4-26b", mac_gemma["name"],
                                      mac_gemma["details"]["format"], mac_gemma["digest"], size=mac_gemma["size"],
                                      source="https://ollama.com/library/gemma4:26b-a4b")
    for identifier, model in ARCHIVE_ALIASES.items():
        if model == "inkling-2-mini":
            continue
        artifacts[model+"-archive"] = artifact(model+"-archive",model,identifier,
            "gguf" if model=="nanbeige-43" else "other", quantization="Q4_K_M" if model=="nanbeige-43" else None)

    bmax = campaign("bmax-final", "bmax", "yannickameur", "yannickameur", None, None, reference=True,
                    pull_request="https://github.com/yannickameur/local-ai-mini-pc-benchmark/pull/5",
                    evidence=[relative(BMAX/"summary.json"),relative(BMAX/"inventory.json")],
                    notes="Published under project stewardship. Exact benchmark commit was not recorded. Measurement author confirmed by the project maintainer. Dated runs span more than one day.")
    for row in read(BMAX / "summary.json")["runs"]:
        if row["family"] not in benchmarks:
            continue
        row["source_record"] = relative(BMAX/"summary.json")+"#"+row["id"]
        directory = BMAX / "runs" / row["id"]
        evidence = [relative(p) for p in (directory/"run.json", directory/"independent-validation.json") if p.is_file()]
        evidence += [relative(p) for p in sorted(directory.glob("*-agentic*.json"))]
        if row["status"] != "not_run":
            row["started_at"] = run_time(directory)
        if row["status"] == "completed" and row["family"] == "LRU":
            row.update(visible=int(row["qualified"]), visible_total=1)
        timing = "task_wall_including_load" if "wall_seconds" in row else "attempt_wall"
        cfg = configuration(version=inventory["ollama"], backend="Vulkan" if row.get("offloaded_layers") else None,
                            context_tokens=row["context"], flash_attention=True if row.get("flash")=="enabled" else None,
                            kv_k=row.get("k_type"), kv_v=row.get("v_type"), load="cold_runner", timing=timing,
                            **({"notes": f"Requested cache: {row['cache']}; effective cache unavailable."}
                               if not row.get("k_type") else {}))
        rep = re.search(r"-r([123])(?:-|$)", row["id"])
        repetition = int(rep[1]) if rep else 1
        if row["id"].endswith("-retry"):
            repetition = 2
        if row["status"] == "session_interrupted":
            repetition = 1
            cfg["notes"] = "Session ended mid-attempt."
        bmax["runs"].append(normalized_run(bmax["id"], "bmax", artifacts[row["model"]], benchmarks[row["family"]],
                                           cfg, repetition, row, evidence, page_bytes=inventory["page_bytes"]))
    dates = [row["started_at"][:10] for row in bmax["runs"] if row["started_at"]]
    if dates:
        bmax["executed_on"] = min(dates)
    write("campaigns", bmax)

    mac = campaign("mac-m2-final", "mac-m2", "yannickameur", "yannickameur", None, None, reference=True,
                   evidence=[relative(MAC/"summary.json")], notes="Published under project stewardship. See archived runs for runner evidence.")
    for trial in read(MAC/"summary.json")["trials"]:
        name = trial["model"]
        row = dict(trial, id=trial["profile"]+"-"+trial["family"].lower().replace(" ","-"),
                   status="completed" if trial["status"]=="finished" else "memory_guard",
                   source_record=relative(MAC/"summary.json")+"#"+trial["profile"])
        if trial.get("visible") is not None:
            row.update(visible_total=20, hidden_total=10,
                       qualified=trial.get("qualified") and trial.get("independent_pass"))
        elif trial.get("score"):
            points, total = map(int,trial["score"].split("/"))
            row.update(visible=points,visible_total=total,qualified=points==total)
        item = artifacts["gemma-mac" if name.startswith("gemma") else "qwen3.5:4b"]
        directory = MAC / trial["profile"] / trial["family"]
        evidence = [relative(p) for p in (directory/"run.json",directory/"independent-validation.json",
                                          directory.parent/"model.json") if p.is_file()]
        cfg = configuration(version=mac_inventory["ollama"],backend="Metal",context_tokens=trial["context"],
                            flash_attention=True if trial.get("flash")=="enabled" else None,
                            kv_k=trial.get("k_type"),kv_v=trial.get("v_type"),load="cold_runner",timing="attempt_wall",
                            notes="Mac final wall-clock boundary")
        rep = re.search(r"-r([123])$", trial["profile"])
        mac["runs"].append(normalized_run(mac["id"],"mac-m2",item,benchmarks[trial["family"]],cfg,
                                          int(rep[1]) if rep else 1,row,evidence))
    write("campaigns", mac)

    source = ROOT / "results/data/agentic-v3.csv"
    old = campaign("bmax-historical","bmax","yannickameur", "yannickameur", None, None, reference=True,evidence=[relative(source)],
                   notes="Original timing series. Model digests and exact benchmark commit unavailable.")
    with source.open() as stream:
        for record, model in zip(csv.DictReader(stream), ("qwen-35-4b","gemma-4-26b")):
            row = dict(id=model,status="completed",qualified=True,visible=int(record["visible_passed"]),visible_total=20,
                       hidden=int(record["hidden_passed"]),hidden_total=10,wall_seconds=float(record["wall_seconds"]),
                       peak_system_gib=float(record["system_ram_peak_gib"]),minimum_available_gib=float(record["system_available_min_gib"]),
                       source_record=relative(source)+"#"+record["model"])
            old["runs"].append(normalized_run(old["id"],"bmax",artifacts[model+"-archive"],"agentic-v3",
                                               configuration(backend="Vulkan"),1,row,[relative(source)]))
    matrix = ROOT / "machines/macbook-air-m2-24gb/historical-matrix.csv"
    old["evidence"].append(relative(matrix))
    historic = {"LRU":"lru-bmax-throughput-v1","long-context":"long-context-bmax-archive-v1",
                "BugFix":"bugfix-bmax-archive-v1","Tool Calling":"tool-calling-v1",
                "Agentic V1":"agentic-v1","Agentic V2":"agentic-v2"}
    with matrix.open() as stream:
        for record in csv.DictReader(stream):
            model = ARCHIVE_ALIASES[record["model"]]
            for name,key in historic.items():
                value = record[name]
                if not value:
                    continue
                row = dict(id=f"{model}-{key}",status="completed",source_record=relative(matrix)+"#"+record["model"])
                if value.endswith(" t/s"):
                    row["generation_tokens_per_second"] = float(value.split()[0])
                elif value == "no final code":
                    row["stop_reason"] = "No final code recorded"
                else:
                    points,total = (int(n) for n in value.split("/"))
                    row.update(visible=points,visible_total=total,qualified=points==total)
                old["runs"].append(normalized_run(old["id"],"bmax",artifacts[model+"-archive"],key,
                                                   configuration(),1,row,[relative(matrix)]))
    write("campaigns", old)


if __name__ == "__main__":
    main()
