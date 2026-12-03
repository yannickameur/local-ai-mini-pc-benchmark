# Community benchmark data / Données communautaires

[Contribution guide](../CONTRIBUTING.md) · [Guide de contribution](../CONTRIBUTING.fr.md)

## Format v1

The [JSON Schemas](../schemas/v1) use Draft 2020-12. The `required` arrays are normative. Fields outside those arrays are optional. A schema explicitly accepts `null` where a field can be unknown. Omit optional metrics that were not measured. Record zero only for an actual measured zero.

| Record | Location | Required information and conventions |
| --- | --- | --- |
| Machine | `data/machines/<id>.json` | Stable ID, name, architecture, CPU, GPU class, RAM bytes and OS. Add driver, kernel and Docker versions where available. Optional `price` holds amount, ISO-style currency code, date, hardware scope and declared or documented provenance. A documented price requires redacted evidence. |
| Model | `data/models/<id>.json` | Commercial name, publisher, version, architecture, total parameter count, license, official HTTPS page and modalities. Use null for unknown historical or publisher metadata. Active parameters and publisher logo are optional. |
| Artifact | `data/artifacts/<id>.json` | Model ID, runtime ID, format, weight quantization, byte size, download source, digest and digest type. Manifest and file digests are distinct. Compatibility, template and template SHA-256 are optional. Reuse an existing entry when the full manifest is identical. |
| Inference | Run's `configuration` | Engine and version, backend, context in tokens, Flash Attention, K and V formats, load state and timing boundary. Unknown effective historical settings stay null. Include the Docker image, seed, temperature and generation budget when known. |
| Campaign | `data/campaigns/<id>.json` | Unique ID, machine, submitter and measurement author, execution date, protocol, benchmark Git commit, provenance and runs. A PR link and consenting public author name are optional. Reference archives can retain explicitly unknown operators, dates and commits. |
| Result | Campaign's `runs` | Unique run ID, campaign, machine, model, artifact, suite version, configuration, repetition index, time, duration, execution, functional score, provenance reference and evidence. |
| Evidence | `data/evidence/<campaign-id>/` | Redacted JSON, JSONL, NDJSON, CSV, TXT, Markdown or logs. Paths are repository-relative. Keep each file under 8 MB, with no executable files or symlinks. |

Time keys ending in `_seconds` use seconds, byte keys use bytes, rates use tokens per second, token and request counts are counts, percentages cover 0 to 100 and temperature is in °C. 1 MiB = 1,048,576 bytes and 1 GiB = 1,073,741,824 bytes. `input_tokens_per_second` uses uncached input tokens divided by prefill seconds when both counts are available. Linux system peak uses `MemTotal - MemAvailable`. Linux availability and PSI use separate fields. Mac Metal working-set observations and other memory counters preserve their source definitions. Never combine these into a cross-platform memory aggregate.

Execution statuses are `completed`, `timeout`, `memory_guard`, `thermal_guard`, `generation_limit`, `unsupported`, `interrupted`, `execution_error` and `not_run`. Functional statuses are `passed`, `partially_passed`, `failed` and `not_evaluated`. A partial score can accompany an interruption when measured. Score totals follow [the registry](../data/benchmarks.json). V3 stores visible and hidden scores separately. Loading a model is an environment check and does not award a functional score.

## Provenance and publication

Store `community`, `pending` and `not_independently_reproduced` in a submission. The validator rejects invalid data, and generated reports assign `schema_validated` to validated entries. `schema_invalid` denotes a failed technical check and is excluded from publication. Maintainer reference status and independent reproduction come from [the protected registry](../data/trust.json). To record reproduction after review, enter the original run ID, separately documented reproduction campaign and run, verifier's GitHub handle, date and evidence links. The reproduction must name a different evaluator and use the same artifact and benchmark. Docker revalidation of the same output is evidence of the original run, not a second experimental campaign.

Les résultats communautaires sont déclarés par leurs auteurs. Leur format peut être contrôlé automatiquement, mais leurs performances ne sont pas certifiées par les mainteneurs du projet.

Community PRs append data files. Submit additional measurements under a new campaign ID. Corrections to published records go through maintainer review. The workflow loads validator code and dependencies from the base checkout and reads candidate blobs as data. It rejects edits to trust metadata, references and workflows. Maintainers can run the same check from the trusted branch using the PR number. GitHub Pages builds on trusted `main` only. Unreviewed data is never executed. Synthetic examples are loaded only with `--examples` or in temporary tests.

## Challenge and comparability / Défi et comparabilité

Le BMAX reste le point de référence du défi à moins de 400 €, sans GPU dédié. Les autres machines éclairent les gains mesurés face à une dépense éventuelle. Un prix déclaré distingue l’information donnée par l’auteur d’une preuve d’achat expurgée. Le prix réellement payé pour le BMAX reste inconnu.

Generated CSV, catalogues and plots derive from the JSON. Repetitions are grouped only within one campaign, machine, artifact, benchmark version, protocol, benchmark commit and effective configuration. The report shows the count and range. A single measurement has no median. Cross-machine charts show separate observations and label the profile and timing boundaries. Prices are shown in original currencies with their scope; the site does not calculate an ROI from unmatched protocols or missing prices.

Reference views point to the original BMAX and Mac evidence. The migration script can regenerate the views. Historical prompts, raw logs, original timing precision and manifests remain in their archives. Reference files with unknown historical metadata retain that uncertainty instead of substituting current inventory values.
