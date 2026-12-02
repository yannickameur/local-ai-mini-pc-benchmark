# Comparaison des machines

Français | [English](comparison.en.md)

| Matériel ou logiciel | Jarvis | MacBook Air M2 |
| --- | --- | --- |
| Machine | BMAX B8A Pro G9C1 | MacBook Air (M2, 2022), Mac14,2 |
| CPU et architecture | Ryzen 7 8745HS, x86-64 | Apple M2, ARM64, 8 cœurs |
| GPU | Radeon 780M intégrée | Apple M2 intégré, 10 cœurs |
| Mémoire | 32 Gio DDR5-4800 partagés | 24 Gio unifiés |
| SSD | Non renseigné ici | 1 To |
| Système | Ubuntu 26.04 | macOS 27.2.1 (26B131), Darwin 27.2.0 |
| Ollama | 0.40.19, Vulkan | 0.40.19, MLX sur GPU Metal observé pour Qwen |
| Exécution des tests | Docker sur Linux pour V2/V3 | Docker Desktop, VM Linux ARM64 |
| Refroidissement | Non caractérisé dans l’archive | Passif |
| Prix d’achat constaté | Non documenté | Non documenté |

[Fiche Jarvis](../machines/jarvis-bmax-b8a-pro/README.md) · [Fiche Mac](../machines/macbook-air-m2-24gb/README.md)

## Mesures et comparaison par épreuve

| Épreuve | Jarvis | MacBook Air M2 |
| --- | --- | --- |
| LRU | Huit débits publiés, de 3,43 à 58,61 t/s | Voir les tentatives et débits individuels. L’essai initial Qwen a été interrompu après 226 s. |
| Contexte long | Qwen détecte 3/3 anomalies, 454,22 t/s d’ingestion et 19,24 t/s de génération en 50,54 s | Qwen détecte 3/3 anomalies sur les trois essais. Sur le serveur initial, modèle déchargé, 223,69 t/s d’ingestion et 18,65 t/s de génération en 89,90 s selon Ollama. |
| BugFix | Scores d’anciennes suites indépendantes de neuf tests | Nouvelle suite de huit tests reportée séparément. |
| Tool Calling | Sélection et arguments de cinq demandes | Même tâche, appels structurés évalués sans exécution. |
| Agentic V1 | Cinq tests sur l’hôte | Même projet et mêmes tests, validation en conteneur. |
| Agentic V2 | Qwen et Gemma, 20 tests visibles chacun | Voir les résultats individuels et le statut des modèles. |
| Agentic V3 | Qwen 30/30 en 63,45 s, Gemma 30/30 en 99,29 s | Voir les durées, validations visibles et cachées et arrêt dans le CSV. |

[Résultats Mac par modèle et benchmark](../machines/macbook-air-m2-24gb/results/runs.csv) · [État des combinaisons](../machines/macbook-air-m2-24gb/results/campaign-state.json) · [Données Jarvis](../results/data)

Pour Qwen, les deux traces de contexte long utilisent 18 066 tokens en entrée au premier essai. Les deux répétitions à chaud du Mac en ont repris 18 062 et 18 065 du cache. Les écarts de débit entre machines décrivent des configurations complètes. L’empreinte Jarvis manque, le format des poids et le moteur diffèrent, et le débit à chaud du Mac est influencé par la réutilisation du prompt. Une attribution à la seule architecture matérielle n’est pas possible.

Les durées V1 incluent des mécanismes de validation différents. Les mesures de RAM, mémoire libre, swap et pression mémoire ont des définitions et unités spécifiques à chaque OS. La capacité de contexte demandée et les tokens effectivement ingérés sont disponibles séparément dans les données Mac. Un essai absent ou écarté par précaution n’établit pas une incompatibilité.

## Tuning

Les [séries Jarvis](../results/data/gemma-context.csv) donnent le débit de Gemma entre 4 096 et 32 768 de contexte alloué et les journaux historiques détaillent la mémoire du cache KV. Pour le Mac, la configuration observée et le suivi permettent de vérifier quels réglages ont été réellement essayés. Les réglages Vulkan et TTM sont propres à Jarvis. [Configuration Mac](../machines/macbook-air-m2-24gb/configuration.json)

GPT-5.6 Luna Low reste une référence distante historique pour Agentic V3. Les médianes et les rangs éventuels portent sur chaque épreuve. Ces projets Python ne mesurent pas la performance générale des modèles.

<!-- machine-results:start -->
### LRU

| Modèle | Jarvis | Mac | Profil Mac | Empreinte Mac | Statut Mac |
| --- | --- | --- | --- | --- | --- |
| qwen3.5:4b | 22.32 t/s | — | — | — | échec d’exécution |
| gemma4:26b-a4b | 31.07 t/s | — | — | — | non exécuté (conservative_weight_cap) |
| lfm2.5:24b | 39.81 t/s | — | — | — | non exécuté (memory_pressure_guard_observed_at_qualification) |
| lfm2.5:8b | 58.61 t/s | 39.25 t/s · — | single-model | 9cf756159fc2 | mesuré |
| lfm3:1.7b | 57.52 t/s | 43.10 t/s · 4/4, 4/5, 5/5 | single-model | f609fc0ab12a | mesuré |
| devstral-small-2:24b | 4.89 t/s | — | — | — | non exécuté (memory_pressure_guard_observed_at_qualification) |
| muse-glimmer:30b | 4.32 t/s | — | — | — | non exécuté (conservative_weight_cap) |
| hf.co/axteam/Nanbeige4.3-33B-GGUF:Q4_K_M | 3.43 t/s | — | — | — | non exécuté (conservative_weight_cap) |


### long-context

| Modèle | Jarvis | Mac | Profil Mac | Empreinte Mac | Statut Mac |
| --- | --- | --- | --- | --- | --- |
| qwen3.5:4b | 3/3 | 18.49 t/s · 256.76 in t/s · 3/3 | existing, single-model | 7f3251fa6878 | mesuré |
| gemma4:26b-a4b | 3/3 | — | — | — | non exécuté (conservative_weight_cap) |
| lfm2.5:24b | 3/3 | — | — | — | non exécuté (memory_pressure_guard_observed_at_qualification) |
| lfm2.5:8b | 0/3 | 41.26 t/s · 560.96 in t/s · — | single-model | 9cf756159fc2 | échec d’exécution |
| lfm3:1.7b | 3/3 | 34.72 t/s · 557.28 in t/s · — | single-model | f609fc0ab12a | mesuré |
| devstral-small-2:24b | — | — | — | — | non exécuté (memory_pressure_guard_observed_at_qualification) |
| muse-glimmer:30b | — | — | — | — | non exécuté (conservative_weight_cap) |
| hf.co/axteam/Nanbeige4.3-33B-GGUF:Q4_K_M | — | — | — | — | non exécuté (conservative_weight_cap) |


### BugFix

| Modèle | Jarvis | Mac | Profil Mac | Empreinte Mac | Statut Mac |
| --- | --- | --- | --- | --- | --- |
| qwen3.5:4b | 4/9 | 5/8 · 12.61 s | existing, single-model | 7f3251fa6878 | mesuré |
| gemma4:26b-a4b | 9/9 | — | — | — | non exécuté (conservative_weight_cap) |
| lfm2.5:24b | no final code | — | — | — | non exécuté (memory_pressure_guard_observed_at_qualification) |
| lfm2.5:8b | — | — · 36.39 s | single-model | 9cf756159fc2 | mesuré |
| lfm3:1.7b | — | — · 54.17 s | single-model | f609fc0ab12a | mesuré |
| devstral-small-2:24b | — | — | — | — | non exécuté (memory_pressure_guard_observed_at_qualification) |
| muse-glimmer:30b | — | — | — | — | non exécuté (conservative_weight_cap) |
| hf.co/axteam/Nanbeige4.3-33B-GGUF:Q4_K_M | — | — | — | — | non exécuté (conservative_weight_cap) |


### Tool Calling

| Modèle | Jarvis | Mac | Profil Mac | Empreinte Mac | Statut Mac |
| --- | --- | --- | --- | --- | --- |
| qwen3.5:4b | 5/5 | 5/5 · 10.59 s | existing, single-model | 7f3251fa6878 | mesuré |
| gemma4:26b-a4b | 5/5 | — | — | — | non exécuté (conservative_weight_cap) |
| lfm2.5:24b | 5/5 | — | — | — | non exécuté (memory_pressure_guard_observed_at_qualification) |
| lfm2.5:8b | — | 5/5 · 15.60 s | single-model | 9cf756159fc2 | mesuré |
| lfm3:1.7b | — | 5/5 · 4.10 s | single-model | f609fc0ab12a | mesuré |
| devstral-small-2:24b | — | — | — | — | non exécuté (memory_pressure_guard_observed_at_qualification) |
| muse-glimmer:30b | — | — | — | — | non exécuté (conservative_weight_cap) |
| hf.co/axteam/Nanbeige4.3-33B-GGUF:Q4_K_M | — | — | — | — | non exécuté (conservative_weight_cap) |


### Agentic V1

| Modèle | Jarvis | Mac | Profil Mac | Empreinte Mac | Statut Mac |
| --- | --- | --- | --- | --- | --- |
| qwen3.5:4b | 5/5 | 5/5 · 48.27 s | existing, single-model | 7f3251fa6878 | mesuré |
| gemma4:26b-a4b | 5/5 | — | — | — | non exécuté (conservative_weight_cap) |
| lfm2.5:24b | 0/5 | — | — | — | non exécuté (memory_pressure_guard_observed_at_qualification) |
| lfm2.5:8b | — | 0/5 · 6.61 s | single-model | 9cf756159fc2 | mesuré |
| lfm3:1.7b | — | 5/5 · 58.09 s | single-model | f609fc0ab12a | mesuré |
| devstral-small-2:24b | — | — | — | — | non exécuté (memory_pressure_guard_observed_at_qualification) |
| muse-glimmer:30b | — | — | — | — | non exécuté (conservative_weight_cap) |
| hf.co/axteam/Nanbeige4.3-33B-GGUF:Q4_K_M | — | — | — | — | non exécuté (conservative_weight_cap) |


### Agentic V2

| Modèle | Jarvis | Mac | Profil Mac | Empreinte Mac | Statut Mac |
| --- | --- | --- | --- | --- | --- |
| qwen3.5:4b | 20/20 | 20/20 · 265.01 s | single-model | 7f3251fa6878 | mesuré |
| gemma4:26b-a4b | 20/20 | — | — | — | non exécuté (conservative_weight_cap) |
| lfm2.5:24b | — | — | — | — | non exécuté (memory_pressure_guard_observed_at_qualification) |
| lfm2.5:8b | — | 7/20 · 12.99 s | single-model | 9cf756159fc2 | mesuré |
| lfm3:1.7b | — | 7/20 · 70.79 s | single-model | f609fc0ab12a | mesuré |
| devstral-small-2:24b | — | — | — | — | non exécuté (memory_pressure_guard_observed_at_qualification) |
| muse-glimmer:30b | — | — | — | — | non exécuté (conservative_weight_cap) |
| hf.co/axteam/Nanbeige4.3-33B-GGUF:Q4_K_M | — | — | — | — | non exécuté (conservative_weight_cap) |


### Agentic V3

| Modèle | Jarvis | Mac | Profil Mac | Empreinte Mac | Statut Mac |
| --- | --- | --- | --- | --- | --- |
| qwen3.5:4b | 30/30 | 20/20 + 10/10 · 315.05 s | single-model | 7f3251fa6878 | mesuré |
| gemma4:26b-a4b | 30/30 | — | — | — | non exécuté (conservative_weight_cap) |
| lfm2.5:24b | — | — | — | — | non exécuté (memory_pressure_guard_observed_at_qualification) |
| lfm2.5:8b | — | 7/20 + 5/10 · 16.04 s | single-model | 9cf756159fc2 | mesuré |
| lfm3:1.7b | — | 7/20 + 5/10 · 71.45 s | single-model | f609fc0ab12a | mesuré |
| devstral-small-2:24b | — | — | — | — | non exécuté (memory_pressure_guard_observed_at_qualification) |
| muse-glimmer:30b | — | — | — | — | non exécuté (conservative_weight_cap) |
| hf.co/axteam/Nanbeige4.3-33B-GGUF:Q4_K_M | — | — | — | — | non exécuté (conservative_weight_cap) |
<!-- machine-results:end -->

[Campagne complémentaire du MacBook Air M2](../machines/macbook-air-m2-24gb/advanced/README.md)

[Suivi Docker Desktop à 2 Gio](../machines/macbook-air-m2-24gb/advanced/docker-2g/README.md)

[Dernière qualification MacBook Air M2 et recommandations](../machines/macbook-air-m2-24gb/advanced/final/README.md)
