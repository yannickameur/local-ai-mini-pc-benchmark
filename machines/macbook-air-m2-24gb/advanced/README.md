# MacBook Air M2 · Campagne complémentaire

Français · [English](README.en.md)

Cette campagne conserve les données de la [première campagne](../README.md). Les tableaux sont régénérés à partir des traces originales et des [nouveaux essais](results). Les durées Ollama sont exprimées en secondes après conversion des compteurs API en nanosecondes.

## Pourquoi Agentic V3 prend cinq minutes sur le Mac

L’essai Mac médian a duré 315,05 s, dont 312,92 s comptées par Ollama. Jarvis a pris 63,45 s, dont 62,02 s comptées par Ollama. La différence de génération est de 218,80 s sur l’écart total de 251,59 s. Le débit de génération dans cette tâche est de 18,53 tokens/s sur le Mac médian et de 22,21 tokens/s sur Jarvis. Le Mac a surtout produit 4,33 fois plus de tokens. Les trois essais Mac ont reproduit les mêmes 14 requêtes, 24 appels d’outils exécutés et 5 021 tokens sortants, contre 10 requêtes, 15 appels et 1 160 tokens sur Jarvis. Le chemin de résolution diffère malgré les mêmes scores 30/30.

Le préremplissage ajoute environ 31,88 s d’écart. Le Mac a réutilisé 45 073 tokens sur 53 902, soit 83,6 %, contre 18 401 sur 21 718, soit 84,7 % sur Jarvis. Le volume à traiter après déduction des tokens réutilisés est de 8 829 contre 3 317. Le chargement cumulé est du même ordre. Le temps hors durée Ollama est de 2,13 s sur le Mac médian et 1,43 s sur Jarvis. Il comprend les conteneurs, les échanges HTTP hors temps serveur et le lanceur. Les traces historiques ne chronomètrent pas Docker séparément. Le nouveau lanceur mesure les commandes Docker, leur nettoyage et les échanges HTTP sans transmettre de temps à l’agent.

Dans la médiane Mac, les tours 9 à 11 (une réécriture, un lancement des tests puis une autre réécriture) concentrent 3 858 tokens et environ 212 s de décodage. Ces trois réponses ont aussi du texte libre malgré le mode `think=false`. Jarvis a atteint la validation avec un seul appel de test et sans cette séquence de reprises.

Le nouvel essai MLX instrumenté donne 30/30 en 249,86 s, avec les mêmes 5 021 tokens sortants et 24 appels d’outils. Les six lancements de conteneurs ont pris 1,71 s au total, et leur nettoyage 0,17 s. Les chronomètres HTTP cumulent 247,91 s. Le débit de décodage de 23,07 tokens/s est proche de celui de Jarvis sur cette tâche. [Chronométrage MLX](results/qwen-mlx/Agentic%20V3/timings.json)

## Variantes, mémoire et protocole

- Qwen `qwen3.5:4b` est la variante MLX NVFP4 de la première campagne. Le candidat GGUF `qwen3.5:4b-q4_K_M` vient du registre Ollama. La taille publiée pour Jarvis est du même ordre, mais son manifeste demeure indisponible. Toute différence entre ces variantes peut provenir du runner, de la quantification ou du gabarit. [Variante GGUF Ollama](https://ollama.com/library/qwen3.5:4b-q4_K_M)
- Les deux variantes reprennent les mêmes prompts, paramètres et critères. Les essais démarrent modèle déchargé, avec 4 096 pour LRU et 32 768 pour les autres épreuves. La suite V3 d’origine tourne dans Docker. La validation indépendante reste hors du temps V3 reporté.
- Les profils de cache testent un seul changement à la fois entre Flash désactivé et activé, puis entre FP16, Q8 et Q4 sous Flash demandé. Le corpus de 500 fonctions mesure la qualité et le préremplissage. La liste de jardinage est un contrôle de décodage plafonné à 512 tokens. Le cache effectif doit être confirmé dans le journal du runner. La mémoire GPU mesurée par macOS est globale.
- Gemma a été retesté à 4 096 avec Docker arrêté et les garde-fous mémoire en place. Ce contrôle court ne qualifie ni V3 avec Docker actif ni le contexte long.
- Inkling 2 Mini est ajouté avec le candidat `Inkling-2-Mini.IQ4_NL.gguf` de prithivMLmods. Le registre Hugging Face donne 14 922 755 744 octets et le SHA-256 `018a6ba25efa424f69b5b1b0d7bb3204430aff14ccacc8783986c42937e3d39a`. Parmi les dépôts examinés, c’est le plus petit fichier IQ4_NL identifié. Le support Ollama du modèle officiel et celui de cet artefact GGUF sont distincts. [Fichier GGUF](https://huggingface.co/prithivMLmods/Inkling-2-Mini-GGUF/blob/main/Inkling-2-Mini.IQ4_NL.gguf) · [Notes Ollama](https://github.com/ollama/ollama/releases)

Au LRU, MLX a atteint 240 s sans code final. Le GGUF s’est arrêté après 173,06 s à 23,85 tokens/s, mais son champ de réponse finale est vide. Sa génération mesurée compte donc des tokens de raisonnement et son résultat fonctionnel est également négatif.

Dans la comparaison instrumentée, le GGUF a validé 30/30 en 115,02 s contre 249,86 s pour MLX, soit 54 % de temps en moins sur ces deux essais. Il a généré 1 928 tokens en 11 requêtes et 16 appels d’outils, contre 5 021 tokens, 14 requêtes et 24 appels pour MLX. Son décodage était légèrement plus lent (21,27 contre 23,07 tokens/s). Docker et son nettoyage ont cumulé 1,50 s sous GGUF. En contexte long, les deux variantes ont identifié les trois anomalies, toutes deux dans du JSON entouré de balises Markdown. BugFix 5/8 et Tool Calling 5/5 sont identiques. Ollama rapporte 4,2 milliards de paramètres pour l’artefact GGUF et 4,5 milliards pour le bundle MLX, selon leurs propres métadonnées. Le gain temporel décrit la paire artefact–runner et la trajectoire observée. [Métadonnées](results/model-metadata.json) · [Chronométrage GGUF](results/qwen-gguf/Agentic%20V3/timings.json)

## Vérifications d’implémentation et de mémoire

Dans Ollama 0.40.19, le chemin GGUF transmet les options Flash et les types K/V à `llama-server`. Le chemin MLX crée son client sans ces options et alloue le cache d’après les types des tenseurs K et V. Les profils MLX sont donc des contrôles négatifs du paramétrage Ollama, pas des mesures d’une précision KV effectivement commutée. Côté GGUF, l’état effectif est lu dans les journaux. [Lancement GGUF](https://github.com/ollama/ollama/blob/v0.40.19/llm/llama_server.go) · [Sélection du runner](https://github.com/ollama/ollama/blob/v0.40.19/server/sched.go#L631) · [Cache MLX](https://github.com/ollama/ollama/blob/v0.40.19/mlxrunner/cache/kvcache.go#L70)

Docker au repos représente 1 505,58 Mio de RSS cumulée dans les processus relevés, contre aucun de ces processus lors du relevé arrêté. La VM annonce 8 319 705 088 octets de RAM configurée. L’indicateur de mémoire disponible varie de 87 % à 86 % entre les deux relevés appariés. La RSS agrégée peut compter des pages partagées. La différence d’indicateur inclut l’évolution du cache système.

Gemma a répondu correctement au contrôle court, avec 16 152 662 376 octets résidents côté GPU selon Ollama. Le minimum échantillonné de l’indicateur de mémoire disponible était de 17 %. Le pic de swap était d’environ 2,47 Gio et le téléchargement d’Inkling était en cours pendant cet essai. Ces conditions établissent la faisabilité du chargement court, avec une marge de stabilité limitée. [Trace Gemma](results/gemma-4k-docker-off/load-4k/run.json)

Inkling IQ4_NL a été importé avec l’architecture `inkling2_loop` dans le runner llama.cpp. À 4 096 et Docker arrêté, Ollama a mesuré 15 164 631 940 octets résidents côté GPU. La réponse a atteint le plafond du contrôle de 32 tokens sans fournir l’entier attendu. Le lancement de la matrice repose sur la réussite du chargement et du passage d’inférence. [Trace Inkling](results/inkling-4k-docker-off/load-4k/run.json)

Dans llama.cpp sur Metal à 32 768, les journaux confirment 1 024 Mio en FP16, 544 Mio en Q8 (−46,9 %) et 288 Mio en Q4 (−71,9 %) pour le tampon KV principal. Les quatre profils GGUF ont ingéré 18 066 tokens et trouvé les trois anomalies, toujours avec des balises Markdown autour du JSON. Flash actif en FP16 a ramené le pic GPU global échantillonné de 11,66 à 5,58 Gio sur le corpus long, à taille KV identique. Q8 et Q4 ont mesuré respectivement 5,39 et 4,95 Gio. L’écart FP16/Q8/Q4 ne se traduit pas ici par une accélération systématique. Il s’agit d’un essai par profil et d’un contrôle qualité étroit. [Journaux des profils](results)

Avec Docker actif, le LRU Inkling a été arrêté après 38,46 s. Le dernier minimum échantillonné était de 14 %. Avec Docker arrêté et la même allocation de 4 096, il s’est terminé en 157,81 s, à 15,24 tokens/s, avec un minimum échantillonné de 19 %. La sortie brute comptait 216 lignes et sa syntaxe Python était invalide. Le contexte long à 32 768 a déclenché le garde-fou après 6,09 s même avec Docker arrêté. Les essais agentiques exigent Docker actif pendant l’inférence. Après l’arrêt observé sur le LRU à 4 096, ils ont été écartés. [Matrice et causes d’arrêt](results/summary.json)

Dans le profil supplémentaire à 4 096 et Docker arrêté, Inkling a obtenu 4/5 en Tool Calling en 32,46 s. BugFix s’est terminé en 147,96 s, mais sa sortie de 43 lignes ne passait pas l’analyse syntaxique. Ces contrôles abaissent le contexte par rapport à la matrice standard. Le code est vérifié après le redémarrage de Docker, avec les mêmes critères.

## Reproduction

Avec les deux variantes Qwen installées, Docker Desktop actif, l’image `python:3.12-slim` locale et Ollama au repos sur le port 11434, exécuter `python3 scripts/advanced_macos.py --comparative --cache`. Le profil lourd `--heavy` requiert Docker arrêté et la variante IQ4_NL importée sous `inkling2-mini-iq4-nl:latest`. Le drapeau `--inkling-suite` utilise le résultat du contrôle de chargement précédent. Exécuter `--inkling-docker-off` et `--inkling-short-4k` séparément pendant l’arrêt de Docker, puis `--score-deferred` après son redémarrage. Les tableaux et graphiques sont régénérés par `scripts/report_advanced_macos.py` et `scripts/chart_advanced_macos.py`. [Graphiques](charts)

[Suivi Docker Desktop à 2 Gio](docker-2g/README.md)

[Dernière qualification MacBook Air M2](final/README.md)

<!-- auto -->

| Machine | Total s | Ollama s | Chargement s | Préremplissage s | Décodage s | Entrée | Cache | Hors cache | Sortie | Req. | Outils | Hors Ollama s |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Jarvis | 63.45 | 62.02 | 1.92 | 7.80 | 52.23 | 21718 | 18401 | 3317 | 1160 | 10 | 15 | 1.43 |
| Mac | 263.73 | 261.87 | 1.14 | 33.02 | 227.36 | 53902 | 45073 | 8829 | 5021 | 14 | 24 | 1.86 |
| Mac | 321.70 | 319.56 | 1.45 | 41.29 | 276.39 | 53902 | 45073 | 8829 | 5021 | 14 | 24 | 2.14 |
| Mac | 315.05 | 312.92 | 1.84 | 39.68 | 271.03 | 53902 | 45073 | 8829 | 5021 | 14 | 24 | 2.13 |

| Docker | Free indicator % | Docker RSS MiB | Guest RAM bytes | Swap |
| --- | --- | --- | --- | --- |
| docker-off | 82 | 0.00 | — | total = 1024.00M  used = 149.69M  free = 874.31M |
| docker-off-paired | 87 | 0.00 | — | total = 4096.00M  used = 2436.56M  free = 1659.44M |
| docker-on | 86 | 1505.58 | 8319705088 | total = 4096.00M  used = 2396.56M  free = 1699.44M |

| Profile | Runner Flash | K type | Main KV buffer MiB |
| --- | --- | --- | --- |
| cache-gguf-f16 | enabled | f16 | 1024 |
| cache-gguf-off | disabled | f16 | 1024 |
| cache-gguf-q4 | enabled | q4_0 | 288 |
| cache-gguf-q8 | enabled | q8_0 | 544 |
| cache-mlx-f16 | — | — | — |
| cache-mlx-off | — | — | — |
| cache-mlx-q4 | — | — | — |
| cache-mlx-q8 | — | — | — |

| Profil | Épreuve | Statut | Durée s | Décodage t/s | Entrée | Sortie | Score | Pic GPU octets |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| cache-gguf-f16 | cache-decode | finished | 30.49 | 18.21 | 37 | 512 | — | 5566414848 |
| cache-gguf-f16 | cache-long | finished | 103.33 | 16.69 | 18066 | 132 | 3/3 | 5993185280 |
| cache-gguf-off | cache-decode | finished | 30.46 | 18.66 | 37 | 512 | — | 12433309696 |
| cache-gguf-off | cache-long | finished | 107.30 | 12.56 | 18066 | 132 | 3/3 | 12517261312 |
| cache-gguf-q4 | cache-decode | finished | 32.48 | 17.03 | 37 | 512 | — | 5286330368 |
| cache-gguf-q4 | cache-long | finished | 111.68 | 13.13 | 18066 | 132 | 3/3 | 5312184320 |
| cache-gguf-q8 | cache-decode | finished | 32.47 | 17.49 | 37 | 512 | — | 5699928064 |
| cache-gguf-q8 | cache-long | finished | 123.75 | 10.95 | 18066 | 132 | 3/3 | 5792350208 |
| cache-mlx-f16 | cache-decode | finished | 24.37 | 22.52 | 37 | 512 | — | 5046845440 |
| cache-mlx-f16 | cache-long | finished | 75.04 | 20.14 | 18066 | 126 | 3/3 | 6806749184 |
| cache-mlx-off | cache-decode | finished | 24.38 | 22.44 | 37 | 512 | — | 5246353408 |
| cache-mlx-off | cache-long | finished | 73.01 | 19.89 | 18066 | 126 | 3/3 | 6946144256 |
| cache-mlx-q4 | cache-decode | finished | 24.38 | 22.18 | 37 | 512 | — | 5278547968 |
| cache-mlx-q4 | cache-long | finished | 77.17 | 20.11 | 18066 | 126 | 3/3 | 7104200704 |
| cache-mlx-q8 | cache-decode | finished | 26.42 | 20.44 | 37 | 512 | — | 5339054080 |
| cache-mlx-q8 | cache-long | finished | 75.06 | 19.98 | 18066 | 126 | 3/3 | 7001309184 |
| gemma-4k-docker-off | load-4k | finished | 19.66 | 6.06 | 28 | 3 | — | 17061380096 |
| inkling-4k-docker-off | load-4k | finished | 10.09 | 16.70 | 28 | 32 | — | 16269459456 |
| inkling-docker-off | LRU | finished | 157.81 | 15.24 | 67 | 2328 | — | 16327835648 |
| inkling-docker-off | long-context | memory_pressure_guard | 6.09 | — | — | — | — | 14567505920 |
| inkling-qualified | LRU | memory_pressure_guard | 38.46 | — | — | — | — | 16662003712 |
| inkling-short-4k | BugFix | finished | 147.96 | 14.69 | 377 | 2048 | — | 16213245952 |
| inkling-short-4k | Tool Calling | finished | 32.46 | — | — | — | 4/5 | 16218062848 |
| qwen-gguf | Agentic V3 | finished | 115.02 | 21.27 | 26971 | 1928 | 20/20 + 10/10 | 5855379456 |
| qwen-gguf | BugFix | finished | 14.22 | 20.12 | 311 | 200 | 5/8 | 5531254784 |
| qwen-gguf | LRU | finished | 173.06 | 23.85 | 59 | 4037 | — | 4224352256 |
| qwen-gguf | Tool Calling | finished | 18.29 | — | — | — | 5/5 | 5739675648 |
| qwen-gguf | long-context | finished | 95.58 | 18.48 | 18066 | 132 | 3/3 | 6100664320 |
| qwen-mlx | Agentic V3 | finished | 249.86 | 23.07 | 53902 | 5021 | 20/20 + 10/10 | 6491684864 |
| qwen-mlx | BugFix | finished | 12.20 | 24.00 | 311 | 192 | 5/8 | 5135810560 |
| qwen-mlx | LRU | deadline | 240.09 | — | — | — | — | 5311954944 |
| qwen-mlx | Tool Calling | finished | 10.17 | — | — | — | 5/5 | 5869174784 |
| qwen-mlx | long-context | finished | 71.25 | 20.27 | 18066 | 131 | 3/3 | 7309557760 |
