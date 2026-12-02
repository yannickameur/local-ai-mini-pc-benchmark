# Comparatif des machines — IA locale

Français | [English](comparison.en.md)

Deux machines, neuf modèles locaux étudiés, un objectif : choisir les modèles adaptés à chaque configuration et à chaque tâche. La synthèse privilégie les configurations finales qualifiées, sans reprendre les chronologies de tuning.

## Les deux machines

| Jarvis — BMAX B8A Pro | MacBook Air M2 (2022) |
| :---: | :---: |
| ![Illustration du mini-PC BMAX](images/bmax-b8a-pro.svg) | ![Illustration du MacBook Air](images/macbook-air-m2.svg) |
| Ryzen 7 8745HS · Radeon 780M | Apple M2 · GPU 10 cœurs |
| 32 Gio DDR5-4800 partagés | 24 Gio de mémoire unifiée |
| Ubuntu 26.04 · Vulkan | macOS 27.2.1 · Metal |
| Ollama 0.40.19 · Docker Linux | Ollama 0.40.19 · Docker Desktop 2 Gio |
| [Fiche machine](../machines/jarvis-bmax-b8a-pro/README.md) | [Fiche machine](../machines/macbook-air-m2-24gb/README.md) |

*Illustrations schématiques originales, non photographiques.*

### Jarvis — points forts et limites

- **Atouts :** budget déclaré inférieur à 400 € (prix d'achat non documenté), 32 Gio de RAM, environ 24,5 Gio accessibles à Ollama/Vulkan après réglage TTM ; Qwen et Gemma qualifiés sur Agentic V3.
- **Limites :** mémoire partagée sans GPU dédié ; Gemma atteint 26,35 Gio de RAM système au pic sur V3, avec pression mémoire ; les modèles denses lourds testés sont lents. La stabilité prolongée du réglage TTM n'est pas démontrée.

### MacBook Air M2 — points forts et limites

- **Atouts :** portable, refroidissement passif silencieux, accélération Metal ; Qwen GGUF qualifié à 32K avec cache Q4 ; Gemma réussit les tâches courtes à 2K sous surveillance.
- **Limites :** 24 Gio unifiés et jeu de travail Metal recommandé de 17,76 Gio ; modèles volumineux proches du garde-fou mémoire ; Gemma V3 interrompu et Inkling non qualifié en contexte long. Pas de conclusion thermique au-delà de la courte fenêtre mesurée.

## Modèles retenus par machine

| Usage | Jarvis | MacBook Air M2 |
| --- | --- | --- |
| Développement agentique | **Qwen 3.5 4B** : 30/30, 63,45 s ; faible empreinte système (pic 9,75 Gio). | **Qwen 3.5 4B GGUF** : 30/30 sur 3 répétitions Q4, médiane 86,75 s. |
| Correction ciblée de code | **Gemma 4 26B** : BugFix 9/9 ; V3 30/30 en 99,29 s. Surveillance mémoire nécessaire. | **Gemma 4 26B** : BugFix 8/8 à 2K seulement, sous surveillance. V3 non qualifié. |
| Sélection d'outils | Qwen, Gemma et LFM 24B : 5/5 chacun. Qwen privilégié pour sa faible empreinte. | Qwen GGUF, LFM 3 1.7B et LFM 2.5 8B : 5/5 chacun sur les cas mesurés. Gemma : 5/5 à 2K sous surveillance. |
| Analyse de contexte long | Qwen, Gemma, LFM 24B et LFM 3 1.7B : 3/3 anomalies détectées. | Qwen GGUF : 3/3 ; Gemma : 3/3 près du seuil mémoire, sans qualification agentique à 32K. |

Les rôles REVIEW, QA, ANALYST, ARCHITECT et UX/UI restent à qualifier par des tests dédiés ; les choix ci-dessus ne sont pas un classement universel ni une configuration AIDO déployée.

## Configuration finale

| Réglage | Jarvis | MacBook Air M2 |
| --- | --- | --- |
| Runner / accélération | Vulkan | llama.cpp / Metal pour Qwen GGUF |
| Contexte de référence V3 | 32 768 | 32 768 |
| Flash Attention | Activé | Activé |
| Cache KV | Q8 | Q4 pour Qwen GGUF V3 |
| Parallélisme / modèles résidents | 1 / 1 | 1 / 1 |
| Docker | Linux natif | 2 vCPU, 2 Gio, swap 512 Mio |

Le cache Q4 sur Mac a donné 30/30 à chaque répétition V3, avec 288 Mio de tampon KV principal. Le réglage ne se transpose pas automatiquement au runner MLX.

## Synthèse des neuf modèles locaux

| Modèle | Points forts observés | Points faibles observés | Verdict |
| --- | --- | --- | --- |
| Qwen 3.5 4B | Compact ; V3 30/30 sur les deux machines ; contexte long 3/3 ; outils 5/5. | BugFix partiel (Jarvis 4/9, Mac 5/8 ; suites différentes). LRU Mac sans code final dans les essais comparatifs. | Retenu sur les deux machines ; GGUF sur Mac. |
| Gemma 4 26B-A4B | BugFix 9/9 et V3 30/30 sur Jarvis ; BugFix 8/8 et outils 5/5 à 2K sur Mac. | Forte pression mémoire ; V3 interrompu sur Mac. | Retenu sur Jarvis ; tâches courtes surveillées sur Mac. |
| LFM 2.5 24B | Jarvis : contexte long 3/3, outils 5/5. | Raisonnement verbeux ; BugFix sans code final, V1 0/5 ; sortie longue Mac hors schéma et marge mémoire faible. | Candidat expérimental pour analyse et outils. |
| LFM 2.5 8B | Rapide en génération sur Jarvis ; outils 5/5 sur Mac. | Contexte long Jarvis 0/3 ; V3 Mac 12/30. | Sélection d'outils à explorer ; non retenu pour DEV agentique. |
| LFM 3 1.7B | Très compact ; contexte long Jarvis 3/3 ; outils Mac 5/5 et V1 5/5. | Raisonnement parfois long ; V3 Mac 12/30. | Candidat léger pour tâches simples et outils. |
| Devstral Small 2 24B | Code LRU produit sur Jarvis. | Débit LRU Jarvis 4,89 t/s ; garde-fou mémoire Mac. | Non retenu sur ces configurations. |
| Muse Glimmer 30B | Code LRU produit sur Jarvis. | Débit LRU Jarvis 4,32 t/s ; Mac non qualifié, chargement non tenté. | Non retenu ; qualité générale non évaluée. |
| Nanbeige 4.3 33B Q4 | Inférence possible sur Jarvis après tuning. | Débit LRU Jarvis 3,43 t/s ; poids volumineux ; Mac non tenté. | Non retenu ; qualité générale non évaluée. |
| Inkling 2 Mini IQ4_NL | Charge sur Mac à 4K ; outils 4/5 avec Docker arrêté. | Code LRU/BugFix invalide ; garde-fou à 32K ; agentique non qualifié. | Expérimental ; pas de benchmark Jarvis. |

Les mesures négatives et les cas non exécutés restent distincts. Les résultats d'outils, d'analyse et de correction proviennent des campagnes disponibles ; tous n'ont pas été répétés sous le profil final.

## Lire les résultats

**Agentic V3 :** six fichiers, huit anomalies, vingt tests visibles et dix tests cachés. Qwen obtient 30/30 sur les deux machines ; Jarvis 63,45 s (un essai), Mac 86,75 s (médiane de trois essais Q4). Les poids historiques Jarvis ne sont pas identifiés par empreinte, les runners et les périmètres temporels diffèrent : ce n'est pas un test matériel contrôlé.

La référence cloud historique GPT-5.6 Luna Low obtient 30/30 en 33,56 s, hors validation Docker indépendante finale. Elle n'est pas une troisième machine locale.

Les suites BugFix Jarvis (9 cas) et Mac (8 cas) diffèrent. Les indicateurs mémoire macOS et Linux ne sont pas directement équivalents. Les conclusions portent sur ces exercices, pas sur la qualité générale des modèles.

## Données et reproductibilité

[Résultats Jarvis](../results/data) · [Qualification finale Mac](../machines/macbook-air-m2-24gb/advanced/final/README.md) · [Protocole multi-machine](machine-protocol.md)

Les essais initiaux et intermédiaires sont conservés dans les archives : [première campagne Mac](../machines/macbook-air-m2-24gb/README.md), [tuning complémentaire](../machines/macbook-air-m2-24gb/advanced/README.md), [Docker 2 Gio](../machines/macbook-air-m2-24gb/advanced/docker-2g/README.md). Ils ne sont pas repris comme configurations recommandées.
