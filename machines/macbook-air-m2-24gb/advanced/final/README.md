# Dernière qualification sur MacBook Air M2

Français · [English](README.en.md)

Docker Desktop est fixé à 2 vCPU et 2 Gio. Le [relevé initial](results/initial.json) contient l’heure de démarrage, la pression mémoire, le swap et la mémoire Docker. Le lanceur ne redémarre pas la machine, ne modifie pas les paramètres mémoire macOS et reprend les contrôles de sécurité des campagnes précédentes.

Pour Qwen GGUF, trois essais par cache sont lancés en alternance FP16, Q8 et Q4, avec Flash Attention demandé. Chaque essai démarre modèle déchargé et reprend V3 à 32 768 avec les mêmes prompts, paramètres et tests. La comparaison retient uniquement les types K et V et l’activation de Flash confirmés par llama.cpp. Les durées incluent les validations Docker de la tâche. Une validation indépendante suit chaque essai.

Gemma commence par BugFix, Tool Calling et V3 à 4 096. Les passages à 8 192 et 16 384 sont des sondes de chargement, puis la suite historique est tentée à 32 768 si aucun garde-fou ne s’est déclenché. Après l’arrêt à 4 096 et le retour de la marge mémoire, un profil distinct à 2 048 a été tenté sans reprise de l’escalade. Les essais à contexte réduit conservent les prompts et tests et changent la fenêtre de contexte. Les comparaisons BugFix utilisent la suite de référence du Mac. Une allocation demandée ou annoncée ne démontre pas à elle seule une ingestion équivalente.

Exécuter `caffeinate -i python3 scripts/final_macos.py` puis `python3 scripts/report_final_macos.py`. Les fichiers des [campagnes antérieures](../README.md) sont conservés. [Données](results) · [Graphiques](charts) · [Protocole multi-machine](../../../../docs/machine-protocol.md)

## Configurations recommandées

| Modèle | Tâches et configuration sur ce Mac |
| --- | --- |
| Qwen 3.5 4B GGUF | Agentic V3 à 32 768 avec Flash Attention et cache Q4. Les trois essais ont obtenu 30/30, avec une médiane de 86,75 s et 288 Mio de KV principal. Garder FP16 comme référence de contrôle. Tool Calling a obtenu 5/5 lors de la campagne précédente. BugFix a obtenu 5/8. |
| Qwen 3.5 4B MLX | Alternative pour Tool Calling ou pour comparer le runner. V3 réussit, avec une trajectoire plus longue dans les essais précédents. Les réglages de cache GGUF ne se transposent pas à MLX. |
| Gemma 4 26B | BugFix à 2 048 (8/8) et Tool Calling à 2 048 (5/5), en essai surveillé. BugFix a déclenché le garde-fou à 4 096 et V3 à 2 048. Le protocole historique à 32 768 reste non qualifié pour ces trois tâches. |
| LFM 3 1.7B et LFM 2.5 8B | Sélection d’outils sur les cas mesurés (5/5). Les essais V3 ont obtenu 12/30. |
| LFM 2.5 24B | Expérimentation surveillée avec Docker 2 Gio. Le corpus à 32 768 a terminé près du garde-fou et la sortie n’a pas respecté le schéma. |
| Inkling 2 Mini IQ4_NL | Essais courts à 4 096 sous surveillance. Tool Calling a obtenu 4/5 avec Docker arrêté. Le contexte long à 32 768 et le V3 avec Docker actif restent non qualifiés. |
| Devstral 24B, Muse Glimmer 30B et Nanbeige 33B | Aucune configuration de production qualifiée dans les campagnes sur ce Mac. |

Le choix Q4 est spécifique au V3 mesuré avec Qwen GGUF. Les trois répétitions par profil ne suffisent pas à établir une équivalence de qualité générale. Les anciens LRU Qwen n’ont pas produit de code final dans les conditions comparatives, et les premiers essais LRU des autres modèles ont donné des résultats mixtes. Les nouveaux essais se concentrent sur V3 et Gemma.

<!-- measurements -->

| Cache | Essais | Cache vérifié | Qualifiés | KV Mio | Médiane s | Min s | Max s |
| --- | --- | --- | --- | --- | --- | --- | --- |
| f16 | 3 | 3 | 3 | 1024.00 | 112.10 | 99.46 | 117.10 |
| q8_0 | 3 | 3 | 3 | 544.00 | 117.19 | 103.50 | 121.50 |
| q4_0 | 3 | 3 | 3 | 288.00 | 86.75 | 71.63 | 87.12 |

| Contexte | Épreuve | Statut | Durée s | Mémoire min. % | Score |
| --- | --- | --- | --- | --- | --- |
| 2048 | Agentic V3 | memory_pressure_guard | 24.40 | 12 | — |
| 2048 | BugFix | finished | 24.44 | 15 | 8/8 |
| 2048 | Tool Calling | finished | 14.29 | 16 | 5/5 |
| 4096 | BugFix | memory_pressure_guard | 24.51 | 13 | — |
| 4096 | Tool Calling | not_run_after_guard | — | — | — |
| 4096 | Agentic V3 | not_run_after_guard | — | — | — |
| 8192 | Sonde de chargement | not_run_after_guard | — | — | — |
| 16384 | Sonde de chargement | not_run_after_guard | — | — | — |
| 32768 | BugFix | not_run_after_guard | — | — | — |
| 32768 | Tool Calling | not_run_after_guard | — | — | — |
| 32768 | Agentic V3 | not_run_after_guard | — | — | — |

[Mesures individuelles et allocations KV de Qwen](charts/qwen-v3-cache.svg)
