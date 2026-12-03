# Local AI Mini-PC Benchmark

Français | [English](README.en.md)

## Le challenge : une IA locale sur un mini-PC à moins de 400 €

Jusqu'où peut-on aller avec un mini-PC à moins de 400 €, sans carte graphique dédiée ni API payante pour l'inférence locale ? Le BMAX est la machine de référence de ce challenge (budget déclaré inférieur à 400 €, prix d'achat non documenté).

L'objectif est de mesurer ses capacités réelles en développement, analyse, correction de code et appels d'outils, puis de les confronter à d'autres architectures, y compris des machines plus coûteuses. Les contributions multi-machines prolongent ce challenge : elles permettent d'évaluer ce que l'optimisation logicielle et le choix des modèles rendent possible avec un budget limité.

**Premier résultat :** sur Agentic V3, avec le même artefact Qwen 3.5 4B GGUF et les configurations optimisées de chaque machine, le BMAX obtient 30/30 en 66,76 s contre 86,75 s pour le MacBook Air M2, soit environ 23 % de temps de résolution en moins. Chaque médiane repose sur trois essais réussis. Ce résultat porte sur cet exercice, et non sur les performances générales des deux ordinateurs.

**Ce dépôt est une première archive de reproductibilité, non un classement universel des LLM.** Tous les modèles n'ont pas réalisé toutes les épreuves. Les résultats négatifs sont conservés.

> Les résultats communautaires sont déclarés par leurs auteurs. Leur format peut être contrôlé automatiquement, mais leurs performances ne sont pas certifiées par les mainteneurs du projet.

## Machines

| BMAX | MacBook Air M2 (2022) |
| :---: | :---: |
| <a href="machines/bmax-b8a-pro/README.md"><img src="docs/images/bmax-b8a-pro.svg" width="160" alt="BMAX"></a> | <a href="machines/macbook-air-m2-24gb/README.md"><img src="docs/images/macbook-air-m2.svg" width="160" alt="MacBook Air M2"></a> |
| Ryzen 7 8745HS · Radeon 780M · 32 Gio | Apple M2 · GPU 10 cœurs · 24 Gio |
| Ubuntu · Vulkan | macOS · Metal |
| [Fiche machine](machines/bmax-b8a-pro/README.md) | [Fiche machine](machines/macbook-air-m2-24gb/README.md) |

[Comparatif illustré et sélection des modèles](docs/comparison.md) · [**Participer au benchmark**](CONTRIBUTING.fr.md) · [Rapports communautaires](https://yannickameur.github.io/local-ai-mini-pc-benchmark/index.fr.html)

<!-- machine-summary:start -->
[Configurations retenues et preuves expérimentales](docs/comparison.md)
<!-- machine-summary:end -->

## Modèles testés

| Modèle | Éditeur | Source officielle |
| --- | --- | --- |
| <a href="https://huggingface.co/Qwen/Qwen3.5-4B"><img src="https://cdn-avatars.huggingface.co/v1/production/uploads/6215ca5692c0ecfba9186921/hrRM50-6XcdWgg2AKpENG.jpeg" width="32" height="32" alt="Qwen"> Qwen 3.5 4B</a> | Qwen | [Fiche du modèle](https://huggingface.co/Qwen/Qwen3.5-4B) |
| <a href="https://huggingface.co/google/gemma-4-26B-A4B-it"><img src="https://cdn-avatars.huggingface.co/v1/production/uploads/5dd96eb166059660ed1ee413/WtA3YYitedOr9n02eHfJe.png" width="32" height="32" alt="Google"> Gemma 4 26B-A4B</a> | Google | [Fiche du modèle](https://huggingface.co/google/gemma-4-26B-A4B-it) |
| <a href="https://www.liquid.ai/models"><img src="https://cdn-avatars.huggingface.co/v1/production/uploads/61b8e2ba285851687028d395/EsTgVtnM2IqVRKgPdfqcB.png" width="32" height="32" alt="Liquid AI"> LFM 2.5 24B</a> | Liquid AI | [Fiche du modèle](https://www.liquid.ai/models) |
| <a href="https://huggingface.co/LiquidAI/LFM2.5-8B-A1B"><img src="https://cdn-avatars.huggingface.co/v1/production/uploads/61b8e2ba285851687028d395/EsTgVtnM2IqVRKgPdfqcB.png" width="32" height="32" alt="Liquid AI"> LFM 2.5 8B</a> | Liquid AI | [Fiche du modèle](https://huggingface.co/LiquidAI/LFM2.5-8B-A1B) |
| <a href="https://huggingface.co/LiquidAI/LFM3-1.7B"><img src="https://cdn-avatars.huggingface.co/v1/production/uploads/61b8e2ba285851687028d395/EsTgVtnM2IqVRKgPdfqcB.png" width="32" height="32" alt="Liquid AI"> LFM 3 1.7B</a> | Liquid AI | [Fiche du modèle](https://huggingface.co/LiquidAI/LFM3-1.7B) |
| <a href="https://huggingface.co/mistralai/Devstral-Small-2-24B-Instruct-2512"><img src="https://cdn-avatars.huggingface.co/v1/production/uploads/634c17653d11eaedd88b314d/9OgyfKstSZtbmsmuG8MbU.png" width="32" height="32" alt="Mistral AI"> Devstral Small 2 24B</a> | Mistral AI | [Fiche du modèle](https://huggingface.co/mistralai/Devstral-Small-2-24B-Instruct-2512) |
| <a href="https://huggingface.co/meta-models/Muse-Glimmer-30B"><img src="https://cdn-avatars.huggingface.co/v1/production/uploads/64c115d1f661ace7c4022432/EbzfQisFJBEcKWDWLyV5O.png" width="32" height="32" alt="Meta"> Muse Glimmer 30B</a> | Meta | [Fiche du modèle](https://huggingface.co/meta-models/Muse-Glimmer-30B) |
| <a href="https://huggingface.co/Nanbeige/Nanbeige4.3-33B"><img src="https://cdn-avatars.huggingface.co/v1/production/uploads/646f0d118ff94af23bc44aab/GXHCollpMRgvYqUXQ2BQ7.png" width="32" height="32" alt="Nanbeige LLM Lab"> Nanbeige 4.3 33B Q4</a> | Nanbeige LLM Lab | [Fiche du modèle](https://huggingface.co/Nanbeige/Nanbeige4.3-33B) |
| <a href="https://huggingface.co/thinkingmachines/Inkling-2-Mini"><img src="https://cdn-avatars.huggingface.co/v1/production/uploads/680a76de1b8d08640089fab0/r60-JyW_pv4llgjEyDYj9.png" width="32" height="32" alt="Thinking Machines Lab"> Inkling 2 Mini IQ4_NL</a> | Thinking Machines Lab | [Fiche du modèle](https://huggingface.co/thinkingmachines/Inkling-2-Mini) |

L’artefact Inkling IQ4_NL vérifié a été importé sur BMAX. Le garde-fou de pagination a interrompu les deux chargements à 4K avant génération. Les logos sont ceux des éditeurs, issus de leurs fiches officielles Hugging Face, et non des logos propres à chaque variante. Les liens désignent les modèles d’origine, pas nécessairement les artefacts quantifiés utilisés.

Référence cloud (distincte) : [GPT-5.6 Luna Low via Codex](https://openai.com/codex/).

## Résultats

![Agentic V3 — configurations qualifiées](charts/agentic-v3-final.svg)

| Machine | Modèle retenu | Agentic V3 | Durée |
| --- | --- | --- | --- |
| BMAX | Qwen 3.5 4B GGUF, cache Q8 | 30/30 × 3 | 66,76 s (médiane) |
| BMAX | Gemma 4 26B (historique) | 30/30 | 99,29 s (un essai) |
| Mac M2 | Qwen 3.5 4B GGUF, cache Q4 | 30/30 | 86,75 s (médiane, 3 essais) |

[Points forts, faibles et sélection des modèles](docs/comparison.md) · [Résultats finaux Mac](machines/macbook-air-m2-24gb/advanced/final/README.md) · [Campagne finale BMAX](machines/bmax-b8a-pro/final/README.md) · [Données historiques BMAX](results/data)

Durées propres à cet exercice ; les formats de modèles et périmètres temporels diffèrent. Sur Mac, Gemma est qualifié uniquement pour BugFix et Tool Calling à 2K sous surveillance, pas pour Agentic V3.

![Comparaison des caches KV Qwen sur les deux machines](charts/qwen-kv-comparison.svg)

Même artefact GGUF, 18 essais réussis sur 18 (30/30 chacun). Q8 retenu sur BMAX, Q4 sur Mac. LFM 3 1.7B est également qualifié pour les tâches légères testées (sélection d’outils et V1) sur les deux machines ; V3 reste à 12/30. Le résultat V3 de Gemma sur BMAX est historique et n’a pas été reproduit lors de la campagne finale.

## Reproduire V2 et V3 en local

Prérequis : Python 3, Ollama et modèle local installé, Docker et image `python:3.12-slim`. Utiliser une machine de test isolée, sans secrets ni données de production. Les scripts exécutent du code généré dans Docker avec réseau désactivé et des limites ; cela ne constitue pas une garantie absolue de sécurité.

```bash
docker pull python:3.12-slim
ollama list
export OLLAMA_BENCH_URL=http://127.0.0.1:11434
export BENCH_OUTPUT_DIR="$PWD/new-results"
mkdir -p "$BENCH_OUTPUT_DIR"
python3 scripts/agentic_v3.py qwen3.5:4b
ollama stop qwen3.5:4b
python3 scripts/agentic_v3.py gemma4:26b-a4b
```

Dans un deuxième terminal, lancer `bash scripts/monitor.sh | tee new-results/memory.log`, puis arrêter la surveillance avec Ctrl+C. Utiliser un fichier de log distinct par run. Les scripts Python incluent les projets initiaux, les prompts, les outils et les tests. La branche API payante de V3 a été désactivée dans cette édition ; les adresses et le répertoire de résultats sont configurables. Les scripts ainsi adaptés ont été vérifiés syntaxiquement mais pas rejoués avec Ollama dans l'environnement de préparation de l'archive.

## Contenu et traçabilité

- `scripts/` : scripts V2/V3 adaptés et script de surveillance.
- `scripts/historical/` : scripts historiques [BugFix](scripts/historical/run.py), [Tool Calling](scripts/historical/toolcalling.py) et [Agentic V1](scripts/historical/agentic.py), importés avec anonymisation des valeurs propres à la machine.
- `prompts/` : corpus long original, prompts LRU/BugFix retranscrits et [prompt BugFix original](prompts/bugfix-original.txt).
- `results/logs/` : traces de benchmark disponibles, anonymisées sur certains chemins, noms de machine et identifiants de session ; codes ANSI supprimés des journaux texte.
- `results/data/` : CSV de synthèse et séries temporelles. Les métriques V3 ont été recalculées depuis les journaux et JSON/JSONL originaux. Les débits LRU et la série contexte incluent des mesures historiques retranscrites.
- `charts/` : graphiques SVG de synthèse finale.

À compléter depuis BMAX, si disponibles : journaux de sortie LRU manquants, tests indépendants de BugFix, commandes exactes Codex, empreintes des modèles et de l'image Docker, dates/prix d'achat. Ne pas publier de fichiers de configuration personnels, de clés, de logs hors benchmark ou de secrets.

## Perspectives

Qualifier les profils DEV, REVIEW, QA, ANALYST, ARCHITECT et UX/UI séparément. Ne pas écarter définitivement les modèles peu performants en développement agentique : ils peuvent avoir des compétences différentes. Pas de modification proposée ici de la configuration des agents cloud d'AIDO.

## Limites

Campagne sur deux machines et peu de répétitions, essentiellement Python. Les prompts, budgets, tokeniseurs, caches et orchestrateurs diffèrent selon les expériences. Le temps de chargement dépend notamment du cache système. Les scores ne prédisent ni la qualité sur un projet complexe, ni une performance en UX/UI. L'augmentation TTM a entraîné des épisodes de pression mémoire ; la stabilité à long terme n'a pas été démontrée.

## Licence

[MIT](LICENSE) pour les scripts et la documentation originaux du projet. Les résultats expérimentaux sont partagés pour la reproductibilité, dans la mesure des droits détenus par les contributeurs. Cette licence ne s'étend pas aux poids, logiciels ou marques des modèles tiers ni à leurs licences propres.

## Archives des sources historiques

Les trois scripts historiques et le prompt BugFix original ont déjà été importés depuis BMAX. Le script facultatif `python3 scripts/import_bmax_sources.py ~/aido-benchmarks` est conservé pour documenter l'importation et l'anonymisation des chemins et adresses spécifiques à la machine. Il n'est pas nécessaire de l'exécuter pour disposer des sources publiées.

Le script historique Agentic V1 exécute du code généré sur l'hôte : le conserver pour la traçabilité, **ne pas l'exécuter hors environnement isolé**. Les scripts historiques n'ont pas été validés après adaptation et peuvent encore nécessiter leur organisation de répertoires d'origine. Les versions V2 et V3 adaptées dans `scripts/` restent celles à utiliser pour la procédure de reproduction documentée.

