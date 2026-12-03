"""Generate a static benchmark catalogue from validated v1 JSON."""
import argparse
from collections import defaultdict
import csv
from html import escape
import json
from pathlib import Path
from statistics import median
from urllib.parse import quote

from validate_contributions import ROOT, REPOSITORY, catalog

DISCLAIMER = {
    "fr": "Les résultats communautaires sont déclarés par leurs auteurs. Leur format peut être contrôlé automatiquement, mais leurs performances ne sont pas certifiées par les mainteneurs du projet.",
    "en": "Community results are reported by their authors. Their format can be checked automatically. Project maintainers do not certify the reported performance.",
}
LABELS = {
    "fr": ["Défi BMAX", "Machines", "Modèles", "Benchmarks", "Contributeurs"],
    "en": ["BMAX challenge", "Machines", "Models", "Benchmarks", "Contributors"],
}
COLUMNS = ["Run", "Machine", "Model / artifact", "Benchmark", "Profile", "Time (s)", "Execution", "Functional",
           "Score", "Attribution", "Provenance", "Reproduction", "Evidence"]


BENCHMARK_INFO = {
  "lru-v1": [
    "Génération de code",
    "Code generation",
    "Écrire un cache LRU Python à partir d'une spécification et vérifier son fonctionnement.",
    "Implement a Python LRU cache from a specification and check its behavior."
  ],
  "long-context-v1": [
    "Analyse de contexte long",
    "Long-context analysis",
    "Repérer trois anomalies dans un corpus de 500 fonctions Python.",
    "Find three anomalies in a corpus of 500 Python functions."
  ],
  "bugfix-common-v1": [
    "Correction de bugs",
    "Bug fixing",
    "Corriger une file de tâches existante, évaluée par huit tests.",
    "Repair an existing task queue, evaluated by eight tests."
  ],
  "bugfix-bmax-archive-v1": [
    "Correction de bugs · archive",
    "Bug fixing · archive",
    "Suite historique BMAX de neuf tests, distincte de la suite commune.",
    "Historical BMAX nine-test suite, distinct from the common suite."
  ],
  "tool-calling-v1": [
    "Sélection d’outils",
    "Tool selection",
    "Choisir le bon outil et ses arguments dans cinq situations, sans exécuter les outils.",
    "Select the correct tool and arguments in five cases, without executing the tools."
  ],
  "agentic-v1": [
    "Développement autonome · niveau 1",
    "Autonomous development · level 1",
    "Corriger un petit projet de facturation avec cinq tests.",
    "Repair a small invoice project with five tests."
  ],
  "agentic-v2": [
    "Développement autonome · niveau 2",
    "Autonomous development · level 2",
    "Corriger un projet de six fichiers comportant huit anomalies, avec vingt tests visibles.",
    "Repair a six-file project containing eight defects, with twenty visible tests."
  ],
  "agentic-v3": [
    "Développement autonome · niveau 3",
    "Autonomous development · level 3",
    "Résoudre le projet de six fichiers, avec vingt tests visibles et dix tests cachés pour vérifier les corrections.",
    "Solve the six-file project with twenty visible and ten hidden tests to check the fixes."
  ],
  "lru-bmax-throughput-v1": [
    "Vitesse de génération · archive",
    "Generation speed · archive",
    "Mesure historique du débit de génération BMAX, sans score fonctionnel indépendant.",
    "Historical BMAX generation throughput without independent functional scoring."
  ],
  "long-context-bmax-archive-v1": [
    "Analyse de contexte long · archive",
    "Long-context analysis · archive",
    "Détection historique de trois anomalies, conservée séparément.",
    "Historical detection of three anomalies, retained separately."
  ]
}

def benchmark_info(key, lang):
    row = BENCHMARK_INFO.get(key, [key,key,"",""])
    return row[0 if lang == "fr" else 1], row[2 if lang == "fr" else 3]


def disclosure(title, content):
    return f'<details class="disclosure"><summary>{escape(title)}</summary>{content}</details>'


def explorer(items, lang, label):
    # Plain links and visible sections remain usable without JavaScript.
    controls = []
    panels = []
    for key, title, description, image, body in items:
        safe = escape(key, quote=True)
        detail = f'<small>{escape(description)}</small>' if description else ""
        controls.append(f'<a class="explorer-tab" href="#{safe}" data-target="{safe}">{image}<span><strong>{escape(title)}</strong>{detail}</span></a>')
        panels.append(f'<section class="explorer-panel" id="{safe}" data-panel="{safe}">{body}</section>')
    return (f'<div class="explorer"><div class="explorer-tabs" aria-label="{escape(label, quote=True)}">'
            + "".join(controls) + '</div><div class="explorer-panels">' + "".join(panels) + '</div></div>')


DISPLAY = {
    "completed": ("Terminé","Completed"), "interrupted": ("Interrompu","Interrupted"),
    "memory_guard": ("Protection mémoire","Memory guard"), "thermal_guard": ("Protection thermique","Thermal guard"),
    "generation_limit": ("Limite de génération","Generation limit"), "not_run": ("Non exécuté","Not run"),
    "timeout": ("Temps limite dépassé","Timed out"), "unsupported": ("Non pris en charge","Unsupported"),
    "execution_error": ("Erreur d'exécution","Execution error"),
    "passed": ("Réussi","Passed"), "partially_passed": ("Partiel","Partial"), "failed": ("Échec","Failed"),
    "not_evaluated": ("Non évalué","Not evaluated"), "maintainer": ("Référence du projet","Project reference"),
    "community": ("Communauté","Community"), "cold_runner": ("Modèle déchargé","Cold runner"),
    "task_wall_including_load": ("Résolution, chargement compris","Task time including load"),
    "attempt_wall": ("Durée de la tentative","Attempt duration"), "unknown": ("Non renseigné","Not recorded"),
}


def display(value, lang):
    return DISPLAY.get(value, (str(value),str(value)))[0 if lang == "fr" else 1]


def fmt(value, lang, digits=2):
    if value is None:
        return "—"
    result = f"{value:.{digits}f}"
    return result.replace(".",",") if lang == "fr" else result


def detail_fields(fields, lang):
    unknown = "Non renseigné" if lang == "fr" else "Not recorded"
    return '<dl class="facts">' + "".join(
        f'<div><dt>{escape(label)}</dt><dd>{escape(str(value) if value is not None else unknown)}</dd></div>'
        for label,value in fields) + '</dl>'


def configuration_details(run, lang):
    fr = lang == "fr"
    c = run["configuration"]
    fields = [
        ("Moteur" if fr else "Engine",c["engine"]), ("Version",c["version"]),
        ("Accélération GPU" if fr else "GPU backend",c["backend"]),
        ("Fenêtre de contexte" if fr else "Context window",str(c["context_tokens"])+" tokens" if c["context_tokens"] is not None else None),
        ("Cache KV — clés / valeurs" if fr else "KV cache — keys / values", " / ".join(str(x) for x in (c["kv_k"],c["kv_v"]) if x is not None) or None),
        ("Flash Attention", ("Activée" if fr else "Enabled") if c["flash_attention"] is True else ("Désactivée" if fr else "Disabled") if c["flash_attention"] is False else None),
        ("Chargement" if fr else "Loading",display(c["load"],lang)),
        ("Périmètre du chronométrage" if fr else "Timing boundary",display(c["timing"],lang)),
    ]
    return detail_fields(fields,lang)


def filtered_runs(data, records, reproduced, lang):
    fr = lang == "fr"
    records = list(records)
    fields = [
        ("machine", "Machine", [(key,data["machines"][key]["name"]) for key in sorted({r["machine"] for _,r in records})]),
        ("model", "Modèle" if fr else "Model", [(key,data["models"][key]["name"]) for key in sorted({r["model"] for _,r in records})]),
        ("origin", "Provenance" if fr else "Origin", [("maintainer","Référence du projet" if fr else "Project reference"),("community","Communauté" if fr else "Community")]),
        ("benchmark", "Épreuve" if fr else "Benchmark", [(key,benchmark_info(key,lang)[0]) for key in sorted({r["benchmark"] for _,r in records})]),
        ("execution", "Exécution" if fr else "Execution", [(key,display(key,lang)) for key in sorted({r["execution"] for _,r in records})]),
    ]
    filters=[]
    for field,label,options in fields:
        if len(options) < 2:
            continue
        all_label = "Tous" if fr else "All"
        opts = f'<option value="">{all_label}</option>' + "".join(
            f'<option value="{escape(key, quote=True)}">{escape(name)}</option>' for key,name in options)
        filters.append(f'<label>{escape(label)}<select data-filter="{field}">{opts}</select></label>')
    headers = ("Épreuve / machine","Modèle","Score","Durée","Débit","Statut / provenance","Détails") if fr else (
        "Benchmark / machine","Model","Score","Time","Throughput","Status / origin","Details")
    rows=[]
    for (campaign,run), row in zip(records,run_rows(data,records,reproduced,lang)):
        origin = campaign["provenance"]["origin"]
        attrs = "".join(f' data-{field}="{escape(str(value),quote=True)}"' for field,value in
                        (("machine",run["machine"]),("model",run["model"]),("origin",origin),("benchmark",run["benchmark"]),("execution",run["execution"])))
        score = run["score"]
        points = "—"
        split = ""
        if score is not None:
            total = score["total"] + score.get("hidden_total",0)
            passed = score["passed"] + score.get("hidden_passed",0)
            points = f"{passed}/{total}"
            if "hidden_total" in score:
                split = (f'{score["passed"]}/{score["total"]} '+("visibles" if fr else "visible")+
                         f' · {score["hidden_passed"]}/{score["hidden_total"]} '+("cachés" if fr else "hidden"))
        metrics = run.get("metrics") or {}
        seconds = run["duration_seconds"]
        tps = metrics.get("generation_tokens_per_second")
        duration = fmt(seconds,lang)+" s" if seconds is not None else "—"
        speed = fmt(tps,lang,1)+" t/s" if tps is not None else "—"
        time_label = display(run["configuration"]["timing"],lang) if seconds is not None else ""
        status = display(run["execution"],lang)
        functional = display(run["functional"],lang)
        if run["execution"] == "completed":
            status = functional if run["functional"] != "not_evaluated" else status
        state_class = "good" if run["functional"] == "passed" and run["execution"] == "completed" else "bad" if run["functional"] == "failed" and run["execution"] == "completed" else "muted" if run["execution"] == "not_run" else "warn"
        if run["execution"] != "completed" and run["functional"] != "not_evaluated":
            status += " · " + functional
        author = person(campaign, lang)
        att = reproduced.get(run["id"])
        reproduction = ("Reproduit indépendamment" if fr else "Independently reproduced") if att else ("Non reproduit indépendamment" if fr else "Not independently reproduced")
        metric_labels = [
            ("load_seconds","Chargement (s)","Loading (s)"),
            ("prefill_seconds","Lecture du contexte (s)","Prefill (s)"),
            ("generation_seconds","Génération (s)","Generation (s)"),
            ("input_tokens","Tokens entrants","Input tokens"),
            ("cached_tokens","Tokens en cache","Cached tokens"),
            ("generated_tokens","Tokens générés","Generated tokens"),
            ("requests","Requêtes","Requests"),("tool_calls","Appels d'outils","Tool calls"),
            ("validation_seconds","Validation (s)","Validation (s)")]
        metric_fields = [(f if fr else e,fmt(metrics[k],lang,0 if k in {"input_tokens","cached_tokens","generated_tokens","requests","tool_calls"} else 2)) for k,f,e in metric_labels if metrics.get(k) is not None]
        for k,f,e,divisor,unit in [
            ("kv_bytes","Cache KV","KV cache",2**20,"Mio" if fr else "MiB"),
            ("system_peak_bytes","Pic mémoire système","Peak system memory",2**30,"Gio" if fr else "GiB"),
            ("available_min_bytes","Mémoire disponible minimale","Minimum available memory",2**30,"Gio" if fr else "GiB"),
            ("swap_out_bytes","Écritures swap","Swap writes",2**20,"Mio" if fr else "MiB"),
            ("gpu_shared_peak_bytes","Pic mémoire GPU partagée","Peak shared GPU memory",2**30,"Gio" if fr else "GiB")]:
            if metrics.get(k) is not None:
                metric_fields.append((f if fr else e,fmt(metrics[k]/divisor,lang)+" "+unit))
        details = configuration_details(run,lang)
        if metric_fields:
            details += detail_fields(metric_fields,lang)
        details += '<p class="subtle">'+escape(reproduction)+'</p>'
        if att:
            details += '<p>'+row[11]+'</p>'
        details += '<p>'+author+'</p><p>'+row[12]+'</p>'
        details += disclosure("Identifiants et données brutes" if fr else "Identifiers and raw data",
                              f'<p>{row[0]} · {row[3]}</p><p>{escape(run["artifact"])}</p><p>{escape(str(run.get("stop_reason") or ""))}</p><pre>{escape(json.dumps(metrics,ensure_ascii=False,indent=2))}</pre>')
        detail = disclosure("Voir" if fr else "View",details)
        bench = escape(benchmark_info(run["benchmark"],lang)[0])
        machine = escape(data["machines"][run["machine"]]["name"])
        model = escape(data["models"][run["model"]]["name"])
        values=(f'<strong>{bench}</strong><small>{machine}</small>',model,
                f'<strong class="metric">{points}</strong><small>{escape(split)}</small>',
                f'<strong class="metric">{duration}</strong><small>{escape(time_label)}</small>',
                f'<strong class="metric">{speed}</strong>',
                f'<span class="result-state {state_class}">{escape(status)}</span><small>{escape(display(origin,lang))}</small>',
                detail)
        rows.append(f'<tr{attrs}>'+"".join(f'<td data-label="{escape(h,quote=True)}">{v}</td>' for h,v in zip(headers,values))+"</tr>")
    count_label = "essai(s) affiché(s)" if fr else "run(s) displayed"
    empty = "Aucun essai ne correspond aux filtres." if fr else "No runs match these filters."
    explanation = ("Score : tests réussis / tests exécutés. Durée : périmètre précisé sous la valeur. Débit : tokens générés par seconde, pas vitesse de résolution. — : donnée non disponible."
                   if fr else "Score: tests passed / test total. Time: timing boundary shown below the value. Throughput: generated tokens per second, not task speed. —: unavailable.")
    return ('<div class="filterable"><p class="subtle result-legend">'+escape(explanation)+'</p><div class="filters">'+"".join(filters)+
            f'<p class="filter-count" aria-live="polite" data-count-label="{count_label}">{len(records)} {count_label}</p></div>'
            '<div class="table-scroll readable-results" tabindex="0" role="region" aria-label="Benchmark results"><table><thead><tr>'+
            "".join(f'<th scope="col">{escape(title)}</th>' for title in headers)+
            '</tr></thead><tbody>'+"".join(rows)+'</tbody></table></div>'+
            f'<p class="filter-empty" hidden>{empty}</p></div>')


def local_link(path):
    return REPOSITORY + "/blob/main/" + quote(path, safe="/")


def a(url, label):
    return f'<a href="{escape(url, quote=True)}">{escape(str(label))}</a>'


def table(headers, rows, *, safe=False):
    cells = (lambda value: str(value)) if safe else (lambda value: escape(str(value)))
    return ('<div class="table-scroll" tabindex="0" role="region" aria-label="Benchmark data"><table><thead><tr>' + "".join(f"<th>{escape(title)}</th>" for title in headers) +
            "</tr></thead><tbody>" + "".join("<tr>" + "".join(f"<td>{cells(value)}</td>" for value in row) +
                                            "</tr>" for row in rows) + "</tbody></table></div>")


def page(output, lang, name, title, content):
    fr = lang == "fr"
    names = ("index", "machines", "models", "benchmarks", "contributors")
    home = "index.fr.html" if fr else "index.html"
    current = name.split(".")[0]
    other_lang = "en" if fr else "fr"
    other = ("index.html" if fr else "index.fr.html") if current == "index" else f"{current}.{other_lang}.html"
    nav = []
    for key, label in zip(names, LABELS[lang]):
        href = home if key == "index" else f"{key}.{lang}.html"
        active = ' aria-current="page"' if key == current else ""
        nav.append(f'<a href="{href}"{active}>{escape(label)}</a>')
    nav.append(a(local_link("CONTRIBUTING.fr.md" if fr else "CONTRIBUTING.md"),"Participer" if fr else "Contribute"))
    nav.append(f'<a class="language" href="{other}" hreflang="{other_lang}">{other_lang.upper()}</a>')
    guide = local_link("CONTRIBUTING.fr.md" if fr else "CONTRIBUTING.md")
    contribute = "Participer au défi" if fr else "Join the challenge"
    explore = "Explorer les résultats" if fr else "Explore results"
    actions = (f'<div class="actions"><a class="btn" href="benchmarks.{lang}.html">{explore} ↗</a>'
               f'<a class="btn secondary" href="{escape(guide, quote=True)}">{contribute} ↗</a></div>') if current == "index" else ""
    lead = ("Un mini-PC sans GPU dédié, des modèles locaux, des résultats mesurés. Comparons ce que le matériel peut réellement apporter."
            if fr else "One affordable mini-PC, no dedicated GPU, local models and measured results. Explore what different hardware actually delivers.")
    intro = f'<p class="lead">{escape(lead)}</p>' if current == "index" else ""
    skip = "Aller au contenu" if fr else "Skip to content"
    nav_label = "Navigation principale" if fr else "Main navigation"
    challenge = "Le défi · moins de 400 €" if fr else "The challenge · under €400"
    transparency = "Transparence des mesures" if fr else "Measurement transparency"
    (output / name).write_text(
        f'<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
        f'<title>{escape(title)} | Local AI Benchmark</title><link rel="icon" href="brand.svg" type="image/svg+xml"><link rel="stylesheet" href="theme.css"><script src="explorer.js" defer></script></head><body>'
        f'<a class="skip" href="#main">{skip}</a>'
        f'<header class="topbar"><div class="wrap navwrap"><a class="brand" href="{home}"><img src="brand.svg" alt="" width="46" height="46"><span>Local AI<br>Mini-PC Benchmark<small>Open source · FR / EN</small></span></a>'
        f'<nav class="navlinks" aria-label="{nav_label}">{"".join(nav)}</nav></div></header>'
        f'<div class="hero"><div class="wrap"><p class="eyebrow">{challenge}</p><h1>{escape(title)}</h1>{intro}{actions}</div></div>'
        f'<main class="wrap" id="main"><aside class="note"><strong>{transparency} · </strong>{escape(DISCLAIMER[lang])}</aside>{content}</main>'
        f'<footer class="foot"><div class="wrap"><strong>Local AI Mini-PC Benchmark</strong><span>Open source · MIT · {a(REPOSITORY,"GitHub")} · {a(guide,contribute)}</span></div></footer></body></html>\n',
        encoding="utf-8")


def numeric(value):
    return "—" if value is None else f"{value:.2f}"


def by_repetition(records):
    groups = defaultdict(list)
    for campaign, run in records:
        if (run["execution"] == "completed" and run["functional"] == "passed" and
            run["duration_seconds"] is not None and run["configuration"]["timing"] != "unknown"):
            groups[(campaign["id"],run["machine"],run["benchmark"],run["artifact"],campaign["protocol"],
                    campaign["benchmark_commit"],json.dumps(run["configuration"],sort_keys=True))].append(run)
    return list(groups.values())


def aggregates(records):
    for group in by_repetition(records):
        measured=[run["duration_seconds"] for run in group]
        yield group[0], len(measured), median(measured) if len(measured)>1 else None, min(measured), max(measured)


def svg(path, rows, title, subtitle):
    width = 900
    height = 100+70*len(rows)
    maximum = max((high for _,_,_,_,high in rows),default=1) or 1
    scale = 470/maximum
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img">',
           f'<title>{escape(title)}</title><desc>{escape(subtitle)}</desc>',
           f'<rect width="{width}" height="{height}" rx="14" fill="#fffdf7"/>',
           f'<g font-family="system-ui,sans-serif" fill="#26213e"><text x="20" y="32" font-size="21">{escape(title)}</text>',
           f'<text x="20" y="55" font-size="13">{escape(subtitle)}</text>']
    for i,(label,n,value,low,high) in enumerate(rows):
        y=82+i*70
        color = "#007b80" if i % 2 == 0 else "#7955c3"
        out.append(f'<text x="20" y="{y+17}" font-size="14">{escape(label)}</text>')
        out.append(f'<rect x="295" y="{y}" width="{value*scale:.2f}" height="22" rx="4" fill="{color}"/>')
        out.append(f'<path d="M {295+low*scale:.2f} {y+28} H {295+high*scale:.2f}" stroke="#17233c"/>')
        out.append(f'<text x="780" y="{y+17}" font-size="14">{value:.2f} s · n={n}</text>')
    path.write_text("\n".join(out+["</g></svg>\n"]),encoding="utf-8")


def profile(run):
    c=run["configuration"]
    fields=[c["engine"],c["version"],c["backend"]]
    if c["context_tokens"] is not None:
        fields.append(f'{c["context_tokens"]} tokens')
    if c["kv_k"] is not None:
        fields.append("KV "+str(c["kv_k"]))
    if c["kv_v"] is not None and c["kv_v"] != c["kv_k"]:
        fields.append("V "+str(c["kv_v"]))
    if c["flash_attention"] is not None:
        fields.append("Flash Attention" if c["flash_attention"] else "Flash Attention off")
    return " · ".join(str(value) for value in fields if value is not None)


def person(campaign, lang):
    handle=campaign["measured_by"]
    submitter=campaign["contributor"]
    if handle:
        label=campaign.get("public_name", "@"+handle)
        author=a("https://github.com/"+handle,label)+" "+escape("@"+handle) if label!="@"+handle else a("https://github.com/"+handle,label)
        return author if handle.lower()==submitter.lower() else author+" · "+a("https://github.com/"+submitter,"PR @"+submitter)
    role = ("Mainteneur du projet" if lang == "fr" else "Project maintainer") if campaign["provenance"]["origin"] == "maintainer" else ("Contribution de" if lang == "fr" else "Submitted by")
    note = "Exécutant non renseigné" if lang == "fr" else "Test operator not specified"
    return a("https://github.com/"+submitter,"@"+submitter)+f'<small class="attribution-note" title="{note}">{role}</small>'


def run_rows(data, records, reproduced, lang):
    for campaign, run in records:
        score=run["score"]
        points="—" if score is None else f"{score['passed']}/{score['total']}"
        if score and "hidden_total" in score:
            points += f" + {score['hidden_passed']}/{score['hidden_total']}"
        attestation=reproduced.get(run["id"])
        status="not_independently_reproduced"
        if attestation:
            status="independently_reproduced · "+attestation["date"]+" · "+a("https://github.com/"+attestation["verifier"],"@"+attestation["verifier"])
            status += " · "+" ".join(a(local_link(value),f"Reproduction {i}") for i,value in enumerate(attestation["evidence"],1))
        origin=campaign["provenance"]["origin"]
        tag="Référence projet" if lang=="fr" else "Project reference"
        if origin=="community":
            tag="Communauté" if lang=="fr" else "Community"
        links=[a(local_link(value),f"#{idx}") for idx,value in enumerate(run["evidence"],1)]
        links.append(a(local_link("data/campaigns/"+campaign["id"]+".json"),campaign["id"]))
        if campaign.get("pull_request"):
            links.append(a(campaign["pull_request"],"PR"))
        yield (escape(run["id"]),escape(data["machines"][run["machine"]]["name"]),
               escape(data["models"][run["model"]]["name"]+" / "+run["artifact"]),
               escape(run["benchmark"]+" / "+campaign["protocol"]),escape(profile(run)),numeric(run["duration_seconds"]),
               run["execution"],run["functional"],points,person(campaign, lang),f'<span class="tag">{tag}</span> · schema_validated',status," ".join(links))


def summaries(data, records):
    for run,n,mid,lo,hi in aggregates(records):
        yield (data["machines"][run["machine"]]["name"],run["contribution"],run["benchmark"],run["artifact"],
               profile(run),n,numeric(mid),numeric(lo),numeric(hi))


def generate(root, output):
    data=catalog(root)
    records=[(campaign,run) for campaign in data["campaigns"].values() for run in campaign["runs"]]
    reproduced={row["run"]:row for row in data["trust"]["reproductions"]}
    output.mkdir(parents=True,exist_ok=True)
    for asset in ('theme.css', 'brand.svg', 'explorer.js'):
        (output/asset).write_bytes((Path(__file__).resolve().parents[1]/'site-assets'/asset).read_bytes())
    with (output/"runs.csv").open("w",newline="",encoding="utf-8") as stream:
        writer=csv.writer(stream)
        writer.writerow(["run","campaign","machine","model","artifact","benchmark","protocol","submitter","measured_by","origin",
                         "technical","reproduction","execution","functional","seconds","configuration","metrics"])
        for c,r in records:
            writer.writerow([r["id"],c["id"],r["machine"],r["model"],r["artifact"],r["benchmark"],c["protocol"],
                             c["contributor"],c["measured_by"],c["provenance"]["origin"],"schema_validated",
                             "independently_reproduced" if r["id"] in reproduced else "not_independently_reproduced",
                             r["execution"],r["functional"],r["duration_seconds"],
                             json.dumps(r["configuration"],sort_keys=True),json.dumps(r.get("metrics",{}),sort_keys=True)])
    for lang in ("fr","en"):
        fr=lang=="fr"
        headline=("IA locale à moins de 400 €, sans GPU dédié" if fr else "Local AI under €400, without a dedicated GPU")
        intro=("Le BMAX est la référence du défi. Les autres machines servent à mesurer les gains documentés d’un investissement matériel. "
               "Le budget BMAX est déclaré inférieur à 400 €. Le prix payé est inconnu. Les prix proviennent des configurations listées et ne sont pas convertis."
               if fr else "BMAX anchors the challenge. Other machines show what additional hardware investment delivers in documented tests. "
               "The stated BMAX budget is under €400. The purchase price is unknown. Purchase prices apply to the listed configurations and currencies.")
        limits=("Chaque agrégat porte sur une seule campagne, un artefact, une suite et un profil effectif. "
                "Les profils, systèmes et périmètres différents restent visibles. Aucune valeur mémoire Linux n’est agrégée avec macOS."
                if fr else "Each aggregate uses one campaign, one artifact, one test suite and one effective profile. "
                "Different profiles, systems and timing boundaries remain visible. Linux and macOS memory measures are kept separate.")
        chart=[]
        chosen={"bmax-final":"q8_0","mac-m2-final":"q4_0"}
        for run,n,mid,lo,hi in aggregates(records):
            if (run["benchmark"]=="agentic-v3" and run["artifact"]=="qwen-35-4b-gguf" and run["contribution"] in chosen and
                chosen[run["contribution"]]==run["configuration"]["kv_k"] and mid is not None):
                chart.append((data["machines"][run["machine"]]["name"]+" · "+run["configuration"]["kv_k"],n,mid,lo,hi))
        svg(output/f"reference.{lang}.svg",chart,
            "Défi BMAX à moins de 400 € — Agentic V3" if fr else "BMAX sub-€400 challenge — Agentic V3",
            "BMAX sans GPU dédié. Médianes des profils retenus et un point de comparaison." if fr else
            "BMAX without a dedicated GPU. Medians for selected profiles and one comparison point.")
        chart_html=f'<img class="chart" src="reference.{lang}.svg" alt="{escape(headline)}">'
        counts=defaultdict(int)
        for _,run in records:
            counts[run["execution"]]+=1
        stats = [(len(records), "Essais enregistrés" if fr else "Recorded runs"),
                 (len(data["machines"]), "Machines"),
                 (len(data["models"]), "Modèles" if fr else "Models"),
                 (sum(r["functional"] == "passed" for _,r in records), "Essais réussis" if fr else "Passed runs")]
        overview = '<div class="stats">' + "".join(f'<div class="stat"><strong>{n}</strong><span>{escape(label)}</span></div>' for n,label in stats) + '</div>'
        cards = []
        for key,m in data["machines"].items():
            image_url = REPOSITORY.replace("github.com","raw.githubusercontent.com")+"/main/"+quote(m["image"]) if m.get("image") else None
            image = f'<img src="{escape(image_url, quote=True)}" alt="" loading="lazy">' if image_url else ""
            chip_label = "Référence du défi" if fr else "Challenge reference"
            chip = f'<span class="chip">{chip_label}</span>' if key == "bmax" else ""
            classes = "machine-card reference" if key == "bmax" else "machine-card"
            detail = f'{m["cpu"]} · {m["ram_bytes"]/2**30:g} ' + ("Gio" if fr else "GiB")
            cards.append(f'<a class="{classes}" href="machines.{lang}.html#{escape(key, quote=True)}">{image}<span>{chip}<strong>{escape(m["name"])}</strong><small>{escape(detail)}</small></span></a>')
        heading = "Machines comparées" if fr else "Compared machines"
        overview += f'<h2>{heading}</h2><div class="cards">{"".join(cards)}</div>'
        heading = "Le résultat phare" if fr else "Featured result"
        overview += f'<section class="panel"><h2>{heading}</h2><p>{escape(intro)}</p>{chart_html}<p class="subtle">{escape(limits)}</p></section>'
        cards = []
        for key,m in data["models"].items():
            logo = f'<img src="{escape(m["logo"], quote=True)}" alt="" loading="lazy" referrerpolicy="no-referrer">' if m.get("logo") else '<img src="brand.svg" alt="">'
            cards.append(f'<a class="model-card" href="models.{lang}.html#{escape(key, quote=True)}">{logo}<span><strong>{escape(m["name"])}</strong><small>{escape(m["publisher"])}</small></span></a>')
        heading = "Modèles étudiés" if fr else "Studied models"
        overview += f'<h2>{heading}</h2><div class="cards">{"".join(cards)}</div>'
        heading = "Toutes les mesures" if fr else "All measurements"
        overview += f'<section class="panel"><h2>{heading}</h2>' + table(["Statut" if fr else "Status","Essais" if fr else "Runs"],[(display(key,lang),value) for key,value in sorted(counts.items())])
        overview += disclosure("Résultats détaillés" if fr else "Detailed results",filtered_runs(data,records,reproduced,lang))
        overview += f'<p>{a("runs.csv","CSV ↗")}</p></section>'
        guide = local_link("CONTRIBUTING.fr.md" if fr else "CONTRIBUTING.md")
        heading = "À vous de jouer !" if fr else "Your turn!"
        call = "Une machine, un modèle, une épreuve suffisent. Partagez vos résultats et enrichissez le défi." if fr else "One machine, one model, one benchmark is enough. Share your results and expand the challenge."
        guide_label = "Guide de contribution" if fr else "Contribution guide"
        overview += (f'<section class="panel contribute"><h2>{heading}</h2><p>{call}</p>'
                     f'<a class="btn" href="{escape(guide, quote=True)}">{guide_label} ↗</a></section>')
        page(output,lang,"index.fr.html" if fr else "index.html",headline,overview)

        def sections(collection, fields, render):
            items=[]
            for key, record in data[collection].items():
                matches=[(c,r) for c,r in records if r[fields]==key]
                image_url = record.get("logo") if collection == "models" else None
                if collection == "machines" and record.get("image"):
                    image_url = REPOSITORY.replace("github.com","raw.githubusercontent.com")+"/main/"+quote(record["image"])
                image = f'<img src="{escape(image_url,quote=True)}" alt="" loading="lazy">' if image_url else ""
                title = record["name"]
                desc = record.get("publisher","") if collection == "models" else f'{record["ram_bytes"]/2**30:g} ' + ("Gio" if fr else "GiB")
                body = f'<h2>{escape(title)}</h2>{render(record)}' + assessment(matches,fr)
                body += f'<h3>{"Résultats par épreuve" if fr else "Results by benchmark"}</h3>' + filtered_runs(data,matches,reproduced,lang)
                items.append((key,title,desc,image,body))
            return explorer(items,lang,"Sélection" if fr else "Selection")

        def machine(m):
            # The two original schematics are reviewed reference assets.
            photo=f'<img width="150" src="{REPOSITORY.replace("github.com","raw.githubusercontent.com")}/main/{quote(m["image"])}" alt="{escape(m["name"])}">' if m.get("image") else ""
            price=m.get("price")
            text=("Prix inconnu" if fr else "Price unknown")
            if price:
                text=f"{price['amount']} {price['currency']} · {price['date']} · {price['scope']} · {price['provenance']}"
            proof=" ".join(a(local_link(value),"Evidence") for value in (price or {}).get("evidence",[]))
            hardware = f"{m['cpu']} · {m['architecture']} · {m['os']} · {m.get('gpu') or 'GPU ?'} ({m['gpu_kind']})"
            hardware += f" · {m['ram_bytes']/2**30:.2f} " + ("Gio" if fr else "GiB")
            return photo+f'<p>{escape(hardware)}. {escape(text)} {proof}</p>'

        def model(m):
            logo=f'<img width="34" src="{escape(m["logo"],quote=True)}" alt="{escape(m["publisher"])}">' if m.get("logo") else ""
            details = [m.get("version"),m.get("architecture"),m.get("license"),"/".join(m["modalities"])]
            if m.get("parameters"):
                details.append(f"{m['parameters']:,} parameters")
            if m.get("active_parameters"):
                details.append(f"{m['active_parameters']:,} active")
            artifacts = [(x["id"],x["identifier"],x["format"],x["quantization"] or "—",x["digest_kind"] or "—",
                          x["digest"] or "—",x["size_bytes"] or "—",x.get("template_sha256") or "—",
                          x["source"] or "—") for x in data["artifacts"].values() if x["model"]==m["id"]]
            return (logo+" "+a(m["url"],m["publisher"]) + "<p>"+escape(" · ".join(filter(None,details)))+"</p>" +
                    disclosure("Artefacts et informations techniques" if fr else "Artifacts and technical information",
                    table(["Artifact","Runtime ID","Format","Quantization","Digest type","Digest","Bytes","Template digest","Source"],artifacts)))

        page(output,lang,f"machines.{lang}.html",LABELS[lang][1],sections("machines","machine",machine))
        page(output,lang,f"models.{lang}.html",LABELS[lang][2],sections("models","model",model))
        benchmarks=[]
        order = ["agentic-v3","agentic-v2","agentic-v1","tool-calling-v1","bugfix-common-v1","long-context-v1","lru-v1"]
        keys = order + sorted(set(data["benchmarks"]) - set(order))
        for key in keys:
            if key not in data["benchmarks"]:
                continue
            b = data["benchmarks"][key]
            matches=[(c,r) for c,r in records if r["benchmark"]==key]
            groups = defaultdict(list)
            for run, n, middle, low, high in aggregates(matches):
                c = run["configuration"]
                source = data["campaigns"][run["contribution"]]
                if source["provenance"]["origin"] == "maintainer" and not (
                    key == "agentic-v3" and chosen.get(source["id"]) == c["kv_k"]
                ):
                    continue
                groups[(run["artifact"], c["context_tokens"], source["protocol"], c["timing"])].append(
                    (run,n,middle,low,high))
            charts = []
            for index, (cohort, rows) in enumerate(groups.items(),1):
                file = f"{key}-{index}.{lang}.svg"
                title = benchmark_info(key,lang)[0]
                plotted = [(str(i),n,middle if middle is not None else low,low,high)
                           for i,(_,n,middle,low,high) in enumerate(rows,1)]
                svg(output/file,plotted,title,"Médiane si n > 1, mesure unique si n = 1." if fr else
                    "Median for n > 1. Single measurement for n = 1.")
                key_rows = [(i,data["machines"][r["machine"]]["name"],r["contribution"],profile(r),n,
                             numeric(middle),numeric(low),numeric(high)) for i,(r,n,middle,low,high) in enumerate(rows,1)]
                charts.append(f'<img class="chart" src="{file}" alt="{escape(title)}">' +
                              table(["#","Machine","Campaign","Profile","n","Median (s)","Min (s)","Max (s)"],key_rows))
            name, description = benchmark_info(key,lang)
            protocol = "Protocole technique" if fr else "Technical protocol"
            summary = "Comparaisons par configuration" if fr else "Comparisons by configuration"
            result_heading = "Résultats et preuves" if fr else "Results and evidence"
            body = f'<h2>{escape(name)}</h2><p class="benchmark-description">{escape(description or b["suite"])}</p>'
            body += disclosure(protocol,f'<p><code>{escape(key)}</code> · {escape(b["suite"])}</p>')
            if charts:
                body += f'<h3>{summary}</h3>' + "".join(charts)
            body += f'<h3>{result_heading}</h3>' + filtered_runs(data,matches,reproduced,lang)
            benchmarks.append((key,name,description,"",body))
        page(output,lang,f"benchmarks.{lang}.html",LABELS[lang][3],explorer(benchmarks,lang,"Capacités évaluées" if fr else "Evaluated capabilities"))
        contributors=[]
        campaign_titles = {
            "bmax-final": ("BMAX — campagne finale","BMAX — final campaign"),
            "bmax-historical": ("BMAX — campagne initiale","BMAX — historical campaign"),
            "mac-m2-final": ("MacBook Air M2 — campagne finale","MacBook Air M2 — final campaign"),
        }
        for campaign in data["campaigns"].values():
            cid = campaign["id"]
            title = campaign_titles.get(cid,(cid,cid))[0 if fr else 1]
            contributors.append((person(campaign, lang),a(local_link("data/campaigns/"+cid+".json"),title),
                                 str(len(campaign["runs"])),escape(display(campaign["provenance"]["origin"],lang)),
                                 a(campaign["pull_request"],"PR") if campaign.get("pull_request") else "—"))
        heading = "Campagnes et contributions" if fr else "Campaigns and contributions"
        explanation = ("Le mainteneur est le responsable de la publication des résultats de référence. Lorsque l'exécutant n'a pas été enregistré, son identité n'est pas déduite du compte GitHub. Les contributions externes identifient l'auteur déclaré des mesures."
                       if fr else "The project maintainer publishes the reference results. If the test operator was not recorded, their identity is not inferred from the GitHub account. External contributions identify the declared author of the measurements.")
        headers = ["Attribution","Campagne","Essais enregistrés","Provenance","Pull request"] if fr else ["Attribution","Campaign","Recorded runs","Origin","Pull request"]
        page(output,lang,f"contributors.{lang}.html",LABELS[lang][4],
             f'<section class="panel"><h2>{heading}</h2><p>{escape(explanation)}</p>'+table(headers,contributors,safe=True)+'</section>')


def assessment(records, french):
    passed=sorted({run["benchmark"] for _,run in records if run["functional"]=="passed"})
    limited=sorted({run["benchmark"] for _,run in records if run["functional"] in {"failed","partially_passed"}
                    or run["execution"] not in {"completed","not_run"}})
    if not passed and not limited:
        return ""
    return (f'<p>{"Réussites observées" if french else "Observed passes"}: {escape(", ".join(benchmark_info(key,"fr" if french else "en")[0] for key in passed) or "—")}. '
            f'{"Limites observées" if french else "Observed limitations"}: {escape(", ".join(benchmark_info(key,"fr" if french else "en")[0] for key in limited) or "—")}.</p>')


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    generate(ROOT,args.output)
