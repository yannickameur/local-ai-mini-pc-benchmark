"""Refresh paired benchmark and Apple Silicon qualification tables from measured data."""
import csv
import json
from pathlib import Path
from statistics import median

from campaign_macos import MACHINE, ROOT

RESULTS = MACHINE / "results"
APPLE = RESULTS / "apple-silicon"
EMPTY = "—"


def load(path):
    return json.loads(path.read_text()) if path.exists() else {}


def block(path, key, content):
    start = f"<!-- {key}:start -->"
    end = f"<!-- {key}:end -->"
    new = f"{start}\n{content.rstrip()}\n{end}"
    text = path.read_text()
    if start in text:
        before, tail = text.split(start, 1)
        _, after = tail.split(end, 1)
        text = before + new + after
    else:
        text = text.rstrip() + "\n\n" + new + "\n"
    path.write_text(text)


def display(values, decimals=2):
    entries = [v for v in values if v is not None]
    if not entries:
        return EMPTY
    return f"{median(entries):.{decimals}f}"


def scores(rows, numerator="passed", denominator="total"):
    counts = sorted({(row[numerator], row[denominator]) for row in rows
                     if row.get(numerator) is not None and row.get(denominator)})
    return ", ".join(f"{ok}/{total}" for ok, total in counts) or EMPTY


def table(head, rows):
    return "\n".join(["| " + " | ".join(head) + " |", "| " + " | ".join("---" for _ in head) + " |",
                      *("| " + " | ".join(str(cell).replace("|", "&#124;") for cell in row) + " |" for row in rows)])


def comparisons(runs, french):
    with (MACHINE / "historical-matrix.csv").open() as stream:
        matrix = list(csv.DictReader(stream))
    state = load(RESULTS / "campaign-state.json").get("jobs", {})
    measure = []
    statuses = {"completed": "mesuré" if french else "measured",
                "failed": "échec d’exécution" if french else "execution failed",
                "not_run": "non exécuté" if french else "not run",
                "interrupted": "interrompu" if french else "interrupted"}
    for index, family in enumerate(list(matrix[0])[1:]):
        if index:
            measure.extend(["", ""])
        measure.append("### " + family)
        measure.append("")
        rows = []
        for source in matrix:
            model = source["model"]
            tracked = state.get(f"{model} / {family}", {})
            selected = [run for run in runs if run["model"] == model and run["family"] == family]
            done = [run for run in selected if run["status"] == "completed"]
            versions = {run["digest"] for run in done}
            profiles = sorted({run["profile"] for run in done})
            status = statuses.get(tracked.get("status", "not_run"), tracked.get("status", EMPTY))
            if tracked.get("reason") not in {"planned", "finished", None}:
                status += f" ({tracked['reason']})"
            if family in {"LRU", "long-context"}:
                cold = [run for run in done if run["phase_requested"] == "unloaded"]
                quality = scores(done)
                mac = f"{display(run.get('generation_tps') for run in cold)} t/s"
                if family == "long-context":
                    mac += f" · {display(run.get('ingestion_tps') for run in cold)} in t/s · {quality}"
                else:
                    mac += f" · {quality}"
            else:
                quality = scores(done)
                hidden = scores(done, "hidden_passed", "hidden_total")
                mac = f"{quality} · {display((run.get('agent_wall_seconds') or run.get('wall_seconds')) for run in done)} s"
                if family == "Agentic V3":
                    mac = f"{quality} + {hidden} · {display(run.get('agent_wall_seconds') for run in done)} s"
            rows.append((model, source[family] or EMPTY, mac if done else EMPTY,
                         ", ".join(profiles) or EMPTY, ", ".join(sorted(v[:12] for v in versions)) or EMPTY, status))
        headings = ("Modèle", "Jarvis", "Mac", "Profil Mac", "Empreinte Mac", "Statut Mac") if french else (
            "Model", "Jarvis", "Mac", "Mac profile", "Mac digest", "Mac status")
        measure.append(table(headings, rows))
    return "\n".join(measure)


def qualification(runs, french):
    baseline = []
    profiles = []
    thermal = []
    for row in runs:
        family = row["family"]
        if family in {"apple-baseline-lru", "apple-lru-no-thinking"}:
            baseline.append(row)
        if family in {"apple-profile-short", "apple-context-long"}:
            profiles.append(row)
        if family == "apple-sustained" and row["profile"] == "single-model-awake":
            thermal.append(row)
    baseline.sort(key=lambda row: (row["family"], row["repetition"]))
    profiles.sort(key=lambda row: (row["family"], row["profile"]))
    thermal.sort(key=lambda row: row["repetition"])
    phase_rows = [(r["family"], r["profile"], r["repetition"], r["status"],
                   r.get("effective_context") or EMPTY, r.get("prompt_eval_count", EMPTY),
                   r.get("eval_count", EMPTY), display([r.get("generation_tps")]),
                   r.get("free_indicator_percent_min", EMPTY))
                  for r in (*baseline, *profiles, *thermal)]
    heading = "## Mesures individuelles" if french else "## Individual measurements"
    headers = ("Épreuve", "Profil", "n°", "Statut", "Contexte", "Entrée", "Sortie", "Sortie t/s", "Indicateur mémoire min. %") if french else (
        "Test", "Profile", "No.", "Status", "Context", "Input", "Output", "Output tokens/s", "Memory indicator min. %")
    loads = load(APPLE / "model-qualification.json")
    model_headers = ("Modèle", "Statut", "Empreinte", "Poids (Go)", "Format", "Quantification", "Contextes") if french else (
        "Model", "Status", "Digest", "Weights (GB)", "Format", "Quantization", "Contexts")
    model_rows = [(name, entry["status"], entry.get("digest", "")[:12] or EMPTY,
                   f"{entry['size_bytes'] / 1e9:.2f}" if "size_bytes" in entry else EMPTY,
                   entry.get("details", {}).get("format") or EMPTY,
                   entry.get("details", {}).get("quantization_level") or EMPTY,
                   ", ".join(str(case["context"]) for case in entry.get("contexts", [])
                             if case["status"] == "completed") or EMPTY)
                  for name, entry in loads.items()]
    model_heading = "## Chargements" if french else "## Model loading"
    rendered = f"{heading}\n\n{table(headers, phase_rows)}\n\n{model_heading}\n\n{table(model_headers, model_rows)}"
    selection = load(APPLE / "selected-profile.json")
    if selection.get("status") == "selected":
        heading = "## Profil retenu" if french else "## Selected profile"
        note = ("Le profil `single-model` impose une seule requête et un seul modèle résident. Le journal "
                "du scheduler et la série continue appuient ce choix. Le contexte est défini par épreuve. "
                "Les profils Flash Attention et Q8 restent des essais distincts dont l’effet MLX n’a pas été vérifié."
                if french else
                "The `single-model` profile limits the scheduler to one request and one resident model. "
                "The scheduler log and continuous series support that choice. Context is set per test. "
                "The Flash Attention and Q8 profiles remain separate trials with unverified effects on MLX.")
        rendered += f"\n\n{heading}\n\n{note} [JSON](results/apple-silicon/selected-profile.json)"
    return rendered


def main():
    summary = load(RESULTS / "summary.json")
    for french in (True, False):
        suffix = ".md" if french else ".en.md"
        block(MACHINE / ("apple-silicon" + suffix), "qualification", qualification(summary["runs"], french))
        block(ROOT / "docs" / ("comparison" + suffix), "machine-results", comparisons(summary["runs"], french))
        front = ROOT / ("README" + suffix)
        start = "<!-- macos-summary:start -->"
        if start not in front.read_text():
            saved = front.read_text()
            offset = saved.index("\n\n## ", saved.index("## Machines"))
            front.write_text(saved[:offset] + "\n\n" + start + "\n<!-- macos-summary:end -->" + saved[offset:])
        jobs = load(RESULTS / "campaign-state.json").get("jobs", {})
        complete = sum(job["status"] == "completed" for job in jobs.values())
        if french:
            note = (f"Le suivi Mac comptabilise {complete} combinaisons terminées sur {len(jobs)}. "
                    "Qwen a détecté les trois anomalies du corpus long. Le contrôle LRU avec le raisonnement "
                    "historique a atteint son délai. La page comparative détaille les profils et les limites.")
        else:
            note = (f"The Mac tracker records {complete} completed combinations out of {len(jobs)}. "
                    "Qwen found all three anomalies in the long corpus. The historical-reasoning LRU "
                    "control reached its deadline. The comparison page records profiles and limitations.")
        block(front, "macos-summary", note)



if __name__ == "__main__":
    main()
