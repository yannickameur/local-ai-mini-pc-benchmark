# Local AI Mini-PC Benchmark

Français | [English](README.en.md)

Campagne expérimentale du 29 novembre au 1er décembre 2026. Objectif : identifier les modèles locaux utilisables pour le développement et d'autres métiers de l'IA sur un mini-PC de moins de 400 € (budget déclaré, prix d'achat non documenté ici).

**Ce dépôt est une première archive de reproductibilité, non un classement universel des LLM.** Tous les modèles n'ont pas réalisé toutes les épreuves. Les résultats négatifs sont conservés.

## Machines

| BMAX B8A Pro | MacBook Air M2 (2022) |
| :---: | :---: |
| <a href="machines/bmax-b8a-pro/README.md"><img src="docs/images/bmax-b8a-pro.svg" width="160" alt="BMAX B8A Pro"></a> | <a href="machines/macbook-air-m2-24gb/README.md"><img src="docs/images/macbook-air-m2.svg" width="160" alt="MacBook Air M2"></a> |
| Ryzen 7 8745HS · Radeon 780M · 32 Gio | Apple M2 · GPU 10 cœurs · 24 Gio |
| Ubuntu · Vulkan | macOS · Metal |
| [Fiche machine](machines/bmax-b8a-pro/README.md) | [Fiche machine](machines/macbook-air-m2-24gb/README.md) |

[Comparatif illustré et sélection des modèles](docs/comparison.md) · [Contribuer avec une autre machine](CONTRIBUTING.md)

<!-- macos-summary:start -->
**Comparatif final :** Qwen 3.5 4B réussit Agentic V3 à 30/30 sur les deux machines (BMAX 63,45 s, Mac GGUF Q4 médiane 86,75 s). Gemma est retenu sur BMAX et limité aux tâches courtes surveillées sur Mac. Voir la [fiche comparative illustrée et la synthèse des neuf modèles](docs/comparison.md).
<!-- macos-summary:end -->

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

Inkling 2 Mini a été testé uniquement sur Mac ; il n’a pas encore été testé sur BMAX. Les logos sont ceux des éditeurs, issus de leurs fiches officielles Hugging Face, et non des logos propres à chaque variante. Les liens désignent les modèles d’origine, pas nécessairement les artefacts quantifiés utilisés.

Référence cloud (distincte) : [GPT-5.6 Luna Low via Codex](https://openai.com/codex/).

## Matériel et tuning

BMAX B8A Pro G9C1, Ryzen 7 8745HS, Radeon 780M intégrée, 32 Go DDR5-4800, Ubuntu 26.04, Ollama 0.40.19, Vulkan. Aucune carte graphique dédiée. BIOS V1.4_272 après mise à jour. La mémoire accessible à Vulkan/Ollama est passée d'environ 15,6 à 24,5 Gio après adaptation de la limite TTM ; il s'agit de RAM partagée, pas de VRAM physique supplémentaire.

Voir [configuration et protocole](docs/protocol.md).

## Résultats

![Vitesse brute de génération](charts/generation-lru.png)

Les vitesses brutes historiques proviennent du test LRU (certaines traces de sortie complètes restent à ajouter). Elles ne mesurent pas la qualité du code, et la génération de raisonnement compte dans le débit.

| Modèle | Taille disque approx. | Contexte long (3 anomalies) | BugFix | Tool calling | Agentic V1 | Agentic V2 | Agentic V3 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Qwen 3.5 4B | 3,3 Go | 3/3 | 4/9 | 5/5 | 5/5 | 20/20 | 30/30 |
| Gemma 4 26B-A4B | 18 Go | 3/3 | 9/9 | 5/5 | 5/5 | 20/20 | 30/30 |
| LFM 2.5 24B | 14 Go | 3/3 | Pas de code final | 5/5 | 0/5 | — | — |
| LFM 2.5 8B | 5,2 Go | 0/3 | — | — | — | — | — |
| LFM 3 1.7B | 1,1 Go | 3/3 | — | — | — | — | — |
| Devstral Small 2 24B | 15 Go | — | — | — | — | — | — |
| Muse Glimmer 30B | 18 Go | — | — | — | — | — | — |
| Nanbeige 4.3 33B Q4 | 20 Go | — | — | — | — | — | — |
| GPT-5.6 Luna Low (Codex, cloud) | — | — | — | — | — | — | 30/30 |

— = non évalué. Les suites BugFix de neuf tests ont été reconstruites séparément avec des critères équivalents, mais ne sont pas strictement identiques. Les scores du contexte long sont des annotations des résultats, non un score produit par un script de test automatique. V2 et V3 utilisent le même projet ; V3 ajoute dix tests non transmis à l'agent.

![Durées Agentic V3](charts/agentic-v3-duration.png)

| Modèle | Tests visibles | Tests cachés | Durée | Pic de RAM système | RAM disponible min. |
|---|---:|---:|---:|---:|---:|
| Qwen 3.5 4B | 20/20 | 10/10 | 63,45 s | 9,75 Gio | 20,38 Gio |
| Gemma 4 26B | 20/20 | 10/10 | 99,29 s | 26,35 Gio | 3,78 Gio |
| Luna 5.6 Low | 20/20 | 10/10 | 33,56 s | 4,79 Gio | 25,35 Gio |

La durée des runs locaux inclut les validations Docker initiale et finales ; celle de Codex mesure son exécution, hors validation indépendante finale. L'inférence de Luna est distante. Les trois modèles ont obtenu les mêmes corrections sur ce petit projet ; aucune équivalence générale ne peut en être déduite.

![RAM au cours des runs](charts/agentic-v3-memory.png)

Les courbes commencent à l'instant de lancement de la surveillance, pas exactement au début de la requête. RAM système globale, pas consommation isolée du LLM. Les mesures proviennent de journaux échantillonnés approximativement chaque seconde.

![Contexte et vitesse Gemma](charts/gemma-context.png)

Prompt court identique avec 4K à 32K de contexte alloué. À 4K, les deux buffers KV principaux de Gemma occupent 380 Mio en FP16 et 201,88 Mio en Q8 (−46,9 %). Ce chiffre n'est pas la réduction de la RAM totale, et n'inclut pas les autres buffers.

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
- `charts/` : quatre graphiques PNG.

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

