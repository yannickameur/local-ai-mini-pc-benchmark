# Campagne finale BMAX

Français · [English](README.en.md)

[Inventaire anonymisé](inventory.json) · [Plan des essais](plan.json) · [Résultats et statuts](summary.json) · [Preuves par essai](runs)

La campagne ajoute des mesures Linux/Vulkan aux résultats historiques. L'empreinte complète du manifeste de `qwen3.5:4b` est `d8b0f5e9760cd1682034f292d7ef72ec46f432149be0df7574bf2d6e92e38c04`. Elle correspond à celle de `qwen3.5:4b-q4_K_M` dans la campagne finale Mac. Les empreintes de l'ancien essai BMAX de 63,45 s n'avaient pas été relevées. [Métadonnées de l'essai Mac](../../macbook-air-m2-24gb/advanced/final/results/final-qwen-q4_0-r1/model.json)

<!-- results:start -->
## Nouvelles mesures

### Qwen GGUF — Agentic V3, 32K

| Cache | Réussites confirmées | Temps ou médiane (s) | Étendue (s) | KV (Mio) | Pic de RAM Linux (Gio) |
| --- | ---: | ---: | ---: | ---: | ---: |
| FP16 | 3/3 | 66,68 | 66,32 – 69,05 | 1024 | 12,22 |
| Q8 | 3/3 | 66,76 | 65,74 – 73,57 | 544 | 11,66 |
| Q4 | 3/3 | 93,91 | 90,93 – 94,02 | 288 | 11,35 |

![Comparaison des caches Qwen Vulkan](qwen-kv.svg)

**Profil retenu : Q8.** La sélection exige trois scores de 30/30 vérifiés indépendamment et la confirmation de Flash Attention, K et V. Parmi les profils à moins de 5 % de la médiane la plus rapide, le tampon KV le plus petit prévaut.

### Paliers mémoire Gemma et Inkling

| Modèle | Cache | Contexte | Statut | Disponible min. (Gio) | PSI full max. (%) | Sorties swap (Mio) |
| --- | --- | ---: | --- | ---: | ---: | ---: |
| Gemma 4 26B-A4B | Q8 | 4096 | Garde-fou | 18,88 | 2,17 | 519,32 |
| Inkling 2 Mini IQ4_NL | Q8 | 4096 | Garde-fou | 24,43 | 4,67 | 195,03 |
| Inkling 2 Mini IQ4_NL | Q8 | 4096 | Garde-fou | 25,44 | 1,91 | 434,89 |
| Inkling 2 Mini IQ4_NL | Q8 | 8192 | Non exécuté | — | — | — |
| Inkling 2 Mini IQ4_NL | Q8 | 16384 | Non exécuté | — | — | — |
| Inkling 2 Mini IQ4_NL | Q8 | 32768 | Non exécuté | — | — | — |
| Gemma 4 26B-A4B | Q4 | 4096 | Garde-fou | 26,08 | 0,12 | 284,48 |
| Gemma 4 26B-A4B | Q4 | 8192 | Non exécuté | — | — | — |
| Gemma 4 26B-A4B | Q4 | 16384 | Non exécuté | — | — | — |
| Gemma 4 26B-A4B | Q4 | 32768 | Non exécuté | — | — | — |
| Gemma 4 26B-A4B | Q8 | 8192 | Non exécuté | — | — | — |
| Gemma 4 26B-A4B | Q8 | 16384 | Non exécuté | — | — | — |
| Gemma 4 26B-A4B | Q8 | 32768 | Non exécuté | — | — | — |

### Résultats applicatifs et raisonnement

| Modèle | Épreuve | Statut | Tokens générés | Réponses avec raisonnement | Arrêts au budget |
| --- | --- | --- | ---: | ---: | ---: |
| LFM 2.5 24B | [BugFix (8)](runs/lfm24-bugfix/run.json) | Garde-fou | — | — | — |
| LFM 2.5 8B | [BugFix (8)](runs/lfm8-bugfix/run.json) | Garde-fou | — | — | — |
| LFM 3 1.7B | [BugFix (8)](runs/lfm17-bugfix/run.json) | Garde-fou | — | — | — |
| LFM 3 1.7B | [BugFix (8)](runs/lfm17-bugfix-retry/run.json) | Échec fonctionnel · 7/8 | 341 | 0 | 0 |
| LFM 3 1.7B | [Tool Calling](runs/lfm17-tool-calling/run.json) | Réussi · 5/5 | 85 | 0 | 0 |
| LFM 3 1.7B | [Agentic V1](runs/lfm17-agentic-v1/run.json) | Réussi · 5/5 | 1818 | 0 | 0 |
| LFM 3 1.7B | [Agentic V2](runs/lfm17-agentic-v2/run.json) | Budget de génération · 7/20 | 2286 | 0 | 1 |
| LFM 3 1.7B | [Agentic V3](runs/lfm17-agentic-v3/run.json) | Budget de génération · 7/20 + 5/10 | 2286 | 0 | 1 |
| LFM 2.5 8B | [BugFix (8)](runs/lfm8-bugfix-retry/run.json) | Garde-fou | — | — | — |
| LFM 2.5 8B | Tool Calling | Non exécuté | — | — | — |
| LFM 2.5 8B | Agentic V1 | Non exécuté | — | — | — |
| LFM 2.5 8B | Agentic V2 | Non exécuté | — | — | — |
| LFM 2.5 8B | Agentic V3 | Non exécuté | — | — | — |
| LFM 2.5 24B | [BugFix (8)](runs/lfm24-bugfix-retry/run.json) | Garde-fou | — | — | — |
| LFM 2.5 24B | Agentic V2 | Non exécuté | — | — | — |
| LFM 2.5 24B | Agentic V3 | Non exécuté | — | — | — |
| Inkling 2 Mini IQ4_NL | LRU | Non exécuté | — | — | — |
| Inkling 2 Mini IQ4_NL | BugFix (8) | Non exécuté | — | — | — |
| Inkling 2 Mini IQ4_NL | long-context | Non exécuté | — | — | — |
| Inkling 2 Mini IQ4_NL | Tool Calling | Non exécuté | — | — | — |
| Inkling 2 Mini IQ4_NL | Agentic V1 | Non exécuté | — | — | — |
| Inkling 2 Mini IQ4_NL | Agentic V2 | Non exécuté | — | — | — |
| Inkling 2 Mini IQ4_NL | Agentic V3 | Non exécuté | — | — | — |
| Gemma 4 26B-A4B | Agentic V3 Q4 r1 | Non exécuté | — | — | — |
| Gemma 4 26B-A4B | Agentic V3 Q4 r2 | Non exécuté | — | — | — |
| Gemma 4 26B-A4B | Agentic V3 Q4 r3 | Non exécuté | — | — | — |
| Gemma 4 26B-A4B | BugFix (8) | Non exécuté | — | — | — |
| Gemma 4 26B-A4B | Agentic V3 Q8 r1 | Non exécuté | — | — | — |
| Gemma 4 26B-A4B | Agentic V3 Q8 r2 | Non exécuté | — | — | — |
| Gemma 4 26B-A4B | Agentic V3 Q8 r3 | Non exécuté | — | — | — |

Les scores V3 séparent les tests visibles et cachés. Le LRU vérifie les tests de référence en plus de ceux du modèle. La mesure Qwen historique et les nouveaux essais avec empreinte vérifiée constituent deux séries distinctes.
<!-- results:end -->

Le débit brut Qwen est resté entre 21,18 et 21,87 t/s sur les neuf essais. Q4 a généré 1 621 tokens et fait 11 requêtes par essai, contre 1 160 tokens et 10 requêtes en Q8. Les téléchargements locaux étaient concomitants à une partie du premier bloc. Les blocs suivants ont repris après une interruption de la session.

LFM 3 1.7B a traité les cinq cas de sélection d’outils en 4,01 s au total, à 59,82 tokens générés/s et 85 tokens générés, sans raisonnement séparé. Il a réussi V1 et atteint le budget de génération sur V2 et V3. Le garde-fou de pagination a interrompu les chargements à 4K de Gemma Q8/Q4 et d’Inkling. Les deux Liquid de plus grande taille ont été interrompus au chargement lors des deux essais. La reprise a espacé les groupes de modèles jusqu’à stabilisation pendant au moins 15 s, avec au plus 1 Mio de sorties swap et un PSI mémoire full avg10 inférieur à 0,5 %.

## Résultats historiques et couverture

| Modèle | LRU, débit historique | Contexte long | BugFix historique | Outils | V1 | V2 | V3 |
| --- | ---: | --- | --- | --- | --- | --- | --- |
| Qwen 3.5 4B | 22,32 t/s | 3/3 | 4/9 | 5/5 | 5/5 | 20/20 | 30/30 |
| Gemma 4 26B | 31,07 t/s | 3/3 | 9/9 | 5/5 | 5/5 | 20/20 | 30/30 |
| LFM 2.5 24B | 39,81 t/s | 3/3 | Sans code final | 5/5 | 0/5 | — | — |
| LFM 2.5 8B | 58,61 t/s | 0/3 | — | — | — | — | — |
| LFM 3 1.7B | 57,52 t/s | 3/3 | — | — | — | — | — |
| Devstral Small 2 24B | 4,89 t/s | — | — | — | — | — | — |
| Muse Glimmer 30B | 4,32 t/s | — | — | — | — | — | — |
| Nanbeige 4.3 33B Q4_K_M | 3,43 t/s | — | — | — | — | — | — |
| Inkling 2 Mini IQ4_NL | — | — | — | — | — | — | — |

« — » indique l'absence d'essai documenté. Le débit LRU seul ne démontre pas la qualité du code. Les trois P3 n'ont pas été retéléchargés. Leurs mesures LRU historiques sont faibles sur BMAX et la campagne a privilégié les modèles déjà qualifiés ou susceptibles de laisser plus de marge mémoire. Les deux suites BugFix ont respectivement neuf tests historiques et huit tests communs. Les scores restent distincts. [Matrice historique](../../macbook-air-m2-24gb/historical-matrix.csv)

## Exécution et garde-fous

- Les essais utilisent une instance Ollama en boucle locale et un stockage dédié. Le service partagé, le BIOS et les paramètres mémoire matériels restent hors du protocole de réglage. Chaque nouvel essai démarre avec un runner vide et conserve le cache système du système d'exploitation.
- Les validations réutilisent Docker sans réseau, sans capacités, avec montage du projet en lecture seule, utilisateur non privilégié, 256 Mio, un CPU, 32 processus et un délai d'exécution. En V3, la validation indépendante se déroule après la résolution. Les tests cachés sont injectés après la phase agentique.
- L'échantillonnage Linux relève chaque seconde la mémoire disponible, la pagination, PSI, la mémoire partagée GPU et les capteurs disponibles. Arrêt sous 2 Gio de mémoire disponible, après plus de 128 Mio de sorties swap pendant l'essai, à 5 % de PSI mémoire `full avg10` ou à 90 °C. La suite contrôlée interroge aussi le journal noyau et, si configuré, le service Ollama partagé toutes les cinq secondes.
- Les paliers de mémoire utilisent une génération courte et vérifient l'allocation de la fenêtre configurée. Le contexte long et Agentic V3 mesurent des charges applicatives distinctes. Les pics Linux utilisent `MemTotal - MemAvailable`. Les valeurs macOS ont une autre définition.
- Un essai complet peut échouer aux tests. Les erreurs d'exécution, délais, gardes mémoire et essais absents figurent séparément dans la synthèse. Le texte final, le raisonnement et les déclenchements du budget se lisent séparément dans les réponses.

## Reproduction

Préparer un stockage Ollama dédié avec les artefacts vérifiés de l'[inventaire](inventory.json). L'artefact Inkling utilisé sur Mac est le [fichier IQ4_NL](https://huggingface.co/prithivMLmods/Inkling-2-Mini-GGUF/blob/main/Inkling-2-Mini.IQ4_NL.gguf) de 14 922 755 744 octets, SHA-256 `018a6ba25efa424f69b5b1b0d7bb3204430aff14ccacc8783986c42937e3d39a`. L'import local utilise un Modelfile `FROM` pointant sur le fichier vérifié.

Depuis la racine du dépôt, sur une machine de test disposant de l'image Docker de l'inventaire et du port 21434 libre.

```bash
python3 scripts/campaign_bmax.py machines/bmax-b8a-pro/final/plan.json /tmp/bmax-runs /path/to/ollama-models
python3 scripts/report_bmax.py /tmp/bmax-runs
```

Le lanceur enregistre un `run.json` atomique par essai et conserve les étapes terminées lors d'une reprise. Ajouter `--shared-port` si un service Ollama existant doit aussi être surveillé en boucle locale. Parcourir le motif d'un arrêt avant de poursuivre les essais indépendants. Les preuves publiques incluent les sorties, mesures, validations Docker et extraits du journal du runner pertinents pour les réglages effectifs. Les données antérieures restent dans les archives. [Protocole commun](../../../docs/machine-protocol.md)
