# Comparatif des machines — IA locale

Français | [English](comparison.en.md)

Le challenge reste celui de l'IA locale sur un mini-PC à moins de 400 € (budget déclaré, prix d'achat non documenté). Le BMAX est notre machine de référence ; les autres machines servent à situer ses capacités, ses performances et ses limites. Sur Agentic V3, le BMAX optimisé termine environ 23 % plus rapidement que le MacBook Air M2 optimisé, avec le même artefact Qwen GGUF et le même score de 30/30. Les résultats ne constituent pas un classement général du matériel. La synthèse privilégie les configurations finales qualifiées.

Le BMAX est la référence du défi à moins de 400 €, sans GPU dédié. Les autres machines éclairent les gains d’un matériel plus coûteux sur les épreuves documentées. Le prix d’achat est facultatif. Comparer les configurations documentées en conservant le périmètre des chronomètres.

## Les deux machines

| BMAX | MacBook Air M2 (2022) |
| :---: | :---: |
| ![Illustration du mini-PC BMAX](images/bmax-b8a-pro.svg) | ![Illustration du MacBook Air](images/macbook-air-m2.svg) |
| Ryzen 7 8745HS · Radeon 780M | Apple M2 · GPU 10 cœurs |
| 32 Gio DDR5-4800 partagés | 24 Gio de mémoire unifiée |
| Ubuntu 26.04 · Vulkan | macOS 27.2.1 · Metal |
| Ollama 0.40.19 · Docker Linux | Ollama 0.40.19 · Docker Desktop 2 Gio |
| [Fiche machine](../machines/bmax-b8a-pro/README.md) | [Fiche machine](../machines/macbook-air-m2-24gb/README.md) |

*Illustrations schématiques originales, non photographiques.*

### BMAX — points forts et limites

- **Atouts :** budget déclaré inférieur à 400 € (prix d'achat non documenté), 32 Gio de RAM, environ 24,5 Gio accessibles à Ollama/Vulkan après réglage TTM ; Qwen qualifié aux trois répétitions du profil Agentic V3 retenu.
- **Limites :** mémoire partagée sans GPU dédié ; Gemma a atteint 26,35 Gio de RAM système au pic sur le V3 historique et ses deux nouveaux profils à 4K ont déclenché le garde-fou de pagination ; les modèles denses lourds testés sont lents. La stabilité prolongée du réglage TTM n'est pas démontrée.

### MacBook Air M2 — points forts et limites

- **Atouts :** portable, refroidissement passif silencieux, accélération Metal ; Qwen GGUF qualifié à 32K avec cache Q4 ; Gemma réussit les tâches courtes à 2K sous surveillance.
- **Limites :** 24 Gio unifiés et jeu de travail Metal recommandé de 17,76 Gio ; modèles volumineux proches du garde-fou mémoire ; Gemma V3 interrompu et Inkling non qualifié en contexte long. Pas de conclusion thermique au-delà de la courte fenêtre mesurée.

![Configurations Agentic V3 qualifiées](../charts/agentic-v3-final.svg)

## Modèles retenus par machine

| Usage | BMAX | MacBook Air M2 |
| --- | --- | --- |
| Développement agentique | **Qwen 3.5 4B GGUF, Q8** : 30/30 aux trois essais, médiane de 66,76 s, tampon KV principal de 544 Mio. | **Qwen 3.5 4B GGUF** : 30/30 sur 3 répétitions Q4, médiane 86,75 s. |
| Correction ciblée de code | **Gemma 4 26B** : BugFix historique 9/9 et V3 30/30 en 99,29 s. Les nouveaux chargements Q8 et Q4 ont été interrompus à 4K. | **Gemma 4 26B** : BugFix 8/8 à 2K seulement, sous surveillance. V3 non qualifié. |
| Sélection d'outils | Qwen, Gemma et LFM 24B et LFM 3 1.7B : 5/5 chacun. LFM 3 est le plus compact des candidats testés. | Qwen GGUF, LFM 3 1.7B et LFM 2.5 8B : 5/5 chacun sur les cas mesurés. Gemma : 5/5 à 2K sous surveillance. |
| Analyse de contexte long | Qwen, Gemma, LFM 24B et LFM 3 1.7B : 3/3 anomalies détectées. | Qwen GGUF : 3/3 ; Gemma : 3/3 près du seuil mémoire, sans qualification agentique à 32K. |

Les rôles REVIEW, QA, ANALYST, ARCHITECT et UX/UI restent à qualifier par des tests dédiés ; les choix ci-dessus ne sont pas un classement universel ni une configuration AIDO déployée.

## Configuration finale

| Réglage | BMAX | MacBook Air M2 |
| --- | --- | --- |
| Runner / accélération | Vulkan | llama.cpp / Metal pour Qwen GGUF |
| Contexte de référence V3 | 32 768 | 32 768 |
| Flash Attention | Activé | Activé |
| Cache KV | Q8 pour Qwen GGUF V3 | Q4 pour Qwen GGUF V3 |
| Parallélisme / modèles résidents | 1 / 1 | 1 / 1 |
| Docker | Linux natif | 2 vCPU, 2 Gio, swap 512 Mio |

Le cache Q4 sur Mac a donné 30/30 à chaque répétition V3, avec 288 Mio de tampon KV principal. Le réglage ne se transpose pas automatiquement au runner MLX.

![Comparaison des caches KV Qwen sur les deux machines](../charts/qwen-kv-comparison.svg)

Même artefact GGUF, 18 essais réussis sur 18 (30/30 chacun). Q8 retenu sur BMAX, Q4 sur Mac. 

## Synthèse des neuf modèles locaux

| Modèle | Points forts observés | Points faibles observés | Verdict |
| --- | --- | --- | --- |
| Qwen 3.5 4B | Compact ; V3 30/30 sur les deux machines ; contexte long 3/3 ; outils 5/5. | BugFix partiel (BMAX 4/9, Mac 5/8 ; suites différentes). LRU Mac sans code final dans les essais comparatifs. | Retenu sur les deux machines ; GGUF sur Mac. |
| Gemma 4 26B-A4B | BugFix 9/9 et V3 30/30 sur BMAX ; BugFix 8/8 et outils 5/5 à 2K sur Mac. | Q8 et Q4 interrompus à 4K sur BMAX ; V3 interrompu sur Mac. | Résultat historique BMAX conservé ; tâches courtes surveillées sur Mac. |
| LFM 2.5 24B | BMAX : contexte long 3/3, outils 5/5. | Raisonnement verbeux ; BugFix sans code final, V1 0/5 ; deux nouveaux chargements interrompus sur BMAX ; sortie longue Mac hors schéma et marge mémoire faible. | Candidat expérimental pour analyse et outils. |
| LFM 2.5 8B | Rapide en génération sur BMAX ; outils 5/5 sur Mac. | Contexte long BMAX 0/3 et deux nouveaux chargements interrompus ; V3 Mac 12/30. | Sélection d'outils à explorer ; non retenu pour DEV agentique. |
| LFM 3 1.7B | Très compact ; contexte long BMAX 3/3 ; outils et V1 à 5/5 sur les deux machines. | V3 12/30 sur les deux, avec limite de génération atteinte sur BMAX. | Retenu pour les scénarios légers de sélection d’outils testés. |
| Devstral Small 2 24B | Code LRU produit sur BMAX. | Débit LRU BMAX 4,89 t/s ; garde-fou mémoire Mac. | Non retenu sur ces configurations. |
| Muse Glimmer 30B | Code LRU produit sur BMAX. | Débit LRU BMAX 4,32 t/s ; Mac non qualifié, chargement non tenté. | Non retenu ; qualité générale non évaluée. |
| Nanbeige 4.3 33B Q4 | Inférence possible sur BMAX après tuning. | Débit LRU BMAX 3,43 t/s ; poids volumineux ; Mac non tenté. | Non retenu ; qualité générale non évaluée. |
| Inkling 2 Mini IQ4_NL | Charge sur Mac à 4K ; outils 4/5 avec Docker arrêté. | Code LRU/BugFix invalide ; garde-fou à 32K ; agentique non qualifié. | Même artefact importé sur BMAX ; deux chargements à 4K interrompus par la pagination avant génération. |

Les mesures négatives et les cas non exécutés restent distincts. Les résultats d'outils, d'analyse et de correction proviennent des campagnes disponibles ; tous n'ont pas été répétés sous le profil final.

## Lire les résultats

**Agentic V3** utilise six fichiers, huit anomalies, vingt tests visibles et dix tests cachés. Les deux machines ont utilisé le même artefact Qwen GGUF dans les séries finales. La médiane BMAX Q8 est de 66,76 s (65,74–73,57 s) et celle du Mac Q4 de 86,75 s (71,63–87,12 s). Chaque étendue couvre trois essais à 30/30. Le runner, le backend GPU et le cache diffèrent. L’empreinte manque pour l’essai historique BMAX de 63,45 s.

La référence cloud historique GPT-5.6 Luna Low obtient 30/30 en 33,56 s, hors validation Docker indépendante finale. Elle n'est pas une troisième machine locale.

La suite BugFix historique BMAX compte neuf cas. Les nouveaux essais BMAX utilisent la suite commune Mac de huit cas. Les indicateurs mémoire macOS et Linux ne sont pas directement équivalents. Les conclusions portent sur ces exercices, pas sur la qualité générale des modèles.

## Données et reproductibilité

[Rapports communautaires](https://yannickameur.github.io/local-ai-mini-pc-benchmark/index.fr.html) · [Participer au benchmark](../CONTRIBUTING.fr.md)

[Campagne finale BMAX](../machines/bmax-b8a-pro/final/README.md) · [Résultats historiques BMAX](../results/data) · [Qualification finale Mac](../machines/macbook-air-m2-24gb/advanced/final/README.md) · [Protocole multi-machine](machine-protocol.md)

