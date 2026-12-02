# Qualification Apple Silicon

Français | [English](apple-silicon.en.md)

## État initial

Le programme Swift a identifié le GPU Metal Apple M2 et renvoyé un jeu de travail recommandé de 19 069 665 280 octets (17,76 Gio), soit 74 % des 24 Gio physiques. La taille maximale d’un buffer Metal individuel était de 14 302 248 960 octets. L’allocation rapportée pour le petit processus Swift est propre à ce processus. Le jeu de travail recommandé est un repère de dimensionnement et la réussite des chargements se vérifie indépendamment.

La lecture de `iogpu.wired_limit_mb` et de `iogpu.wired_lwm_mb` a renvoyé `0`, avec `iogpu.dynamic_lwm=1`. Aucun réglage du noyau n’a été modifié. Docker Desktop annonce 7,75 Gio côté VM Linux et huit CPU virtuels. Le processus de virtualisation résidait à environ 1,18 Gio lors du relevé. Les RSS des processus auxiliaires sont publiés séparément. L’indicateur de mémoire de macOS affichait 62 % et le swap était nul. [Relevé initial](results/apple-silicon/initial.json) · [API Metal](https://developer.apple.com/documentation/metal/mtldevice/recommendedmaxworkingsetsize)

## Protocole

1. Serveur Ollama existant sur le port local 11434, Qwen 3.5 4B et prompt LRU historique. Trois tentatives bornées à 240 s, avec génération en flux pour préserver les sorties partielles. Les chunks de flux ne fournissent pas toujours un nombre exact de tokens.
2. Instances temporaires successives sur le port local 11435, sans inférence cloud et sans autre modèle actif. Le journal de démarrage indique les réglages demandés. Le journal du runner sert à vérifier leur effet. Le calcul `17 × 23` constitue un contrôle court et déterministe.
3. Trois essais complémentaires avec le même prompt LRU et le raisonnement désactivé. Ils décrivent une configuration distincte de la référence. La qualité est vérifiée dans Docker.
4. Contextes alloués de 4 096, 8 192, 16 384 et 32 768 tokens. Le corpus original long permet de confronter la capacité allouée au nombre de tokens ingérés et à la détection des anomalies.
5. Qualification séquentielle des modèles, avec une marge de 3 Gio sous la recommandation Metal pour la taille des poids. Ce filtre sert d’estimation prudente avant chargement.
6. Six générations successives avec Qwen et un prompt fixe. Le moniteur journalise les indicateurs natifs accessibles. La variation de débit peut également dépendre du cache, de la longueur et du contenu de la génération. Une baisse de débit seule ne suffit pas à identifier un bridage thermique.

Une variation Flash Attention ou KV se déduit des preuves au niveau du runner. L’option Q4 dépend de la prise en charge effective. `ollama ps` décrit la répartition des poids, tandis que les compteurs d’activité GPU et de mémoire système GPU couvrent l’ensemble de la machine. [Plan de qualification](results/apple-silicon/phase-plan.json) · [Données individuelles](results/runs.csv) · [Graphiques](charts)


## Premiers résultats

- Les trois essais LRU de référence ont atteint le délai sans code final. Les journaux contiennent respectivement 4 138, 3 327 et 3 704 événements de raisonnement, sans événement de réponse. Les métriques finales de débit et de tokens n’ont pas été renvoyées.
- Avec `think=false` et le profil à une requête, le même prompt a produit trois sorties entre 11,01 et 22,64 tokens/s. La première sortie ne passait pas l’analyse syntaxique. Les deux autres ont réussi les quatre tests indépendants, mais la découverte des tests inclus a trouvé zéro test. Ce contrôle supplémentaire change le mode de raisonnement.
- Les neuf configurations ont répondu correctement au contrôle court. Trois tokens de sortie par mesure en font un contrôle de fonctionnement et de réglage, avec trop peu de génération pour classer les débits.
- Le serveur annonce 17,8 Gio en Metal. Qwen a résidé entièrement sur GPU. Sur le corpus long, les quatre réglages de contexte ont tous indiqué 18 066 tokens en entrée et identifié les trois anomalies, y compris quand `ollama ps` annonçait 4 096. Sur ce runner, le contexte affiché ne constitue pas un plafond d’ingestion démontré.
- Les journaux attestent le parallélisme effectif à 1. Ils ne démontrent pas un changement effectif de l’algorithme d’attention ni du type de cache MLX entre FP16 et Q8. Le contrôle Q4 est resté conditionné à cette preuve.
- La première série thermique comporte des interruptions de veille. Ses débits restent consultables, avec les horodatages du flux, et cette série ne permet pas de mesurer une charge continue.

- La série continue de six générations a duré environ 132 s entre les premiers et derniers événements du flux. Le débit s’est maintenu entre 23,67 et 24,09 tokens/s. Le GPU a atteint 100 % d’activité échantillonnée et l’indicateur mémoire a atteint au minimum 54 %. Le swap existant est resté à 24,38 Mio. Le relevé thermique était nominal avant et après. Aucun bridage n’a été observé sur cet intervalle. [Relevés thermiques](results/apple-silicon/sustained-thermal-awake.json)
- LFM 2.5 24B est apparu à 100 % GPU, en llama.cpp avec 4 096 de contexte et une taille d’environ 14 Go. L’essai a été arrêté lorsque l’indicateur mémoire est descendu à 13 % et que 24,38 Mio de swap sont devenus occupés. Le chargement observable ne qualifie pas la stabilité de l’inférence. [Tentative LFM 24B](results/data/0ec40214-50f9-40a5-8a1e-3087f6f76e1d/run.json)


## Reproduction

```bash
python3 scripts/inventory_apple_silicon.py
caffeinate -i python3 scripts/continue_apple_campaign.py --continuous-thermal
python3 scripts/summarize_macos.py
python3 scripts/chart_macos.py
```

L’inventaire requiert Swift et le framework Metal. L’instance de qualification et son journal temporaire sont propres à la campagne. Les exécutions déjà enregistrées sont conservées et les phases peuvent reprendre après interruption. Le lanceur déclenche la campagne générale après la qualification et la sélection d’un profil vérifié.

<!-- qualification:start -->
## Mesures individuelles

| Épreuve | Profil | n° | Statut | Contexte | Entrée | Sortie | Sortie t/s | Indicateur mémoire min. % |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| apple-baseline-lru | existing | 1 | timed_out | — | — | — | — | 62 |
| apple-baseline-lru | existing | 2 | timed_out | — | — | — | — | 61 |
| apple-baseline-lru | existing | 3 | timed_out | — | — | — | — | 63 |
| apple-lru-no-thinking | single-model | 1 | completed | 4096 | 61 | 578 | 11.01 | 64 |
| apple-lru-no-thinking | single-model | 2 | completed | 4096 | 61 | 485 | 22.64 | 63 |
| apple-lru-no-thinking | single-model | 3 | completed | 4096 | 61 | 286 | 22.17 | 63 |
| apple-context-long | context-16384 | 1 | completed | 16384 | 18066 | 126 | 19.45 | 55 |
| apple-context-long | context-32768 | 1 | completed | 32768 | 18066 | 126 | 10.85 | 57 |
| apple-context-long | context-4096 | 1 | completed | 4096 | 18066 | 126 | 18.44 | 55 |
| apple-context-long | context-8192 | 1 | completed | 8192 | 18066 | 126 | 6.02 | 56 |
| apple-profile-short | context-16384 | 1 | completed | 16384 | 27 | 3 | 15.26 | 83 |
| apple-profile-short | context-32768 | 1 | completed | 32768 | 27 | 3 | 15.19 | 83 |
| apple-profile-short | context-4096 | 1 | completed | 4096 | 27 | 3 | 14.56 | 83 |
| apple-profile-short | context-8192 | 1 | completed | 8192 | 27 | 3 | 15.50 | 83 |
| apple-profile-short | flash | 1 | completed | 4096 | 27 | 3 | 14.89 | 83 |
| apple-profile-short | fp16 | 1 | completed | 4096 | 27 | 3 | 14.77 | 83 |
| apple-profile-short | parallel-1 | 1 | completed | 4096 | 27 | 3 | 4.59 | 64 |
| apple-profile-short | q8 | 1 | completed | 4096 | 27 | 3 | 15.52 | 83 |
| apple-profile-short | single-model | 1 | completed | 4096 | 27 | 3 | 8.35 | 83 |
| apple-sustained | single-model-awake | 1 | completed | 4096 | 45 | 512 | 24.09 | 54 |
| apple-sustained | single-model-awake | 2 | completed | 4096 | 45 | 499 | 23.67 | 54 |
| apple-sustained | single-model-awake | 3 | completed | 4096 | 45 | 499 | 23.92 | 55 |
| apple-sustained | single-model-awake | 4 | completed | 4096 | 45 | 499 | 23.99 | 56 |
| apple-sustained | single-model-awake | 5 | completed | 4096 | 45 | 499 | 23.91 | 55 |
| apple-sustained | single-model-awake | 6 | completed | 4096 | 45 | 499 | 24.08 | 56 |

## Chargements

| Modèle | Statut | Empreinte | Poids (Go) | Format | Quantification | Contextes |
| --- | --- | --- | --- | --- | --- | --- |
| lfm3:1.7b | qualified | f609fc0ab12a | 1.68 | safetensors | nvfp4 | 4096, 8192, 16384, 32768 |
| qwen3.5:4b | qualified | 7f3251fa6878 | 3.97 | safetensors | nvfp4 | 4096, 8192, 16384, 32768 |
| lfm2.5:8b | qualified | 9cf756159fc2 | 5.16 | gguf | Q4_K_M | 4096, 8192, 16384, 32768 |
| lfm2.5:24b | memory_pressure_guard_observed | 00a755688d0f | 14.53 | gguf | Q4_K_M | — |
| devstral-small-2:24b | memory_pressure_guard_observed | 24277f07f62d | 15.18 | gguf | Q4_K_M | — |
| gemma4:26b-a4b | deferred_for_metal_headroom | 48eb98ec778c | 16.15 | safetensors | — | — |
| muse-glimmer:30b | deferred_for_metal_headroom | de878ce33ad8 | 18.16 | gguf | Q4_K_M | — |
| hf.co/axteam/Nanbeige4.3-33B-GGUF:Q4_K_M | deferred_for_metal_headroom | 8fd89551b2f7 | 20.05 | gguf | Q4_K_M | — |

## Profil retenu

Le profil `single-model` impose une seule requête et un seul modèle résident. Le journal du scheduler et la série continue appuient ce choix. Le contexte est défini par épreuve. Les profils Flash Attention et Q8 restent des essais distincts dont l’effet MLX n’a pas été vérifié. [JSON](results/apple-silicon/selected-profile.json)
<!-- qualification:end -->
