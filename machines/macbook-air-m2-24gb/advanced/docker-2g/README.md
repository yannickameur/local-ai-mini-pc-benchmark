# Docker Desktop à 2 Gio sur le MacBook Air M2

Français · [English](README.en.md)

La configuration manuelle est passée de 8 à 2 CPU virtuels, de 8 à 2 Gio de RAM et de 1 024 à 512 Mio de swap côté Docker. Docker rapporte 2 062 344 192 octets de RAM effective. Le réglage du swap vient du relevé de l’opérateur. Les restrictions des conteneurs et le seuil du garde-fou macOS sont ceux des campagnes précédentes.

L’opérateur a relevé 1,492 s avant le réglage, puis 0,248 s lors du premier contrôle après réglage et 0,263, 0,205, 0,217, 0,213 et 0,208 s dans la série de cinq répétitions. La moyenne est de 0,2212 s et la médiane de 0,213 s. La baisse observée est de 85,2 % entre la mesure initiale unique et la moyenne après réglage. Le relevé initial unique ne permet pas d’isoler l’effet causal du changement. L’état système communiqué après les répétitions était de 90 % à l’indicateur de mémoire macOS, 2 542,31 Mio de swap occupé et aucun modèle chargé. [Relevé de l’opérateur](results/manual-docker.json)

Le contrôle automatisé utilise une image locale `python:3.12-slim` qui lance `python -B -c pass` avec les restrictions V3, montage compris. La commande exacte du relevé manuel n’a pas été fournie. Cette seconde série vérifie la reproductibilité du démarrage à l’échelle de quelques dixièmes de seconde, et chaque série garde sa propre provenance.

Les deux variantes Qwen reprennent la tâche V3 instrumentée. Le cumul `Docker run` comprend les validations initiale, intermédiaires et finales dans la tâche. `Docker rm` couvre leur nettoyage. Les validations indépendantes exécutées ensuite restent hors de la durée V3. Les durées HTTP et Ollama se recouvrent. Les variantes diffèrent aussi par leurs poids et leur quantification.

La qualification utilise un contrôle arithmétique à 4 096, puis le corpus long à 32 768 avec une limite de 512 tokens, sous réserve du garde-fou. Un contrôle court terminé établit que le modèle a chargé et répondu dans ces conditions. Le score indique si la réponse attendue a été produite. Les pics GPU sont globaux et le swap comprend l’occupation préalable. La [campagne précédente](../README.md) conserve les essais avec Docker à 8 Gio et Docker arrêté.

Pour reproduire cette série sur la configuration active, lancer `caffeinate -i python3 scripts/docker_2g_macos.py`, puis `python3 scripts/report_docker_2g_macos.py`. [Données et journaux](results)

Dans la tâche V3, la durée cumulée des conteneurs et du nettoyage est restée à 1,87 s en MLX pour six validations. En GGUF, cinq validations ont pris 1,50 s sous la configuration précédente et 1,71 s sous la nouvelle. Les deux variantes ont validé 30/30 dans les deux configurations. Le chronométrage du conteneur vide et les temps de validation V3 décrivent des opérations différentes.

Avec Docker à 2 Gio, LFM 24B a terminé à 4 096 et à 32 768, après l’arrêt à 4 096 dans la première campagne. Son résultat arithmétique était incorrect et sa sortie longue hors schéma. Gemma a répondu correctement à 4 096 et trouvé les trois anomalies à 32 768. Il a frôlé le seuil, avec un minimum de 15 % sur le contexte long et jusqu’à 4,72 Gio de swap système échantillonné dans le contrôle court. Inkling a chargé et répondu à 4 096 sans atteindre le résultat arithmétique attendu. Son contexte long a déclenché le garde-fou après 6,09 s. Ces mesures qualifient les essais terminés dans leurs conditions mesurées. La marge de LFM et Gemma au contexte long est faible.

<!-- measurements -->

Contrôle automatisé (s) : 0.178, 0.130, 0.119, 0.173, 0.133. Moyenne 0.1465 s, médiane 0.1327 s.

| Runner | Docker | Statut | Total s | Ollama s | Docker run s | Docker rm s | Docker total s | HTTP open s | HTTP read s | Req. | Out | V / H |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| mlx | 8 GiB | finished | 249.86 | 247.88 | 1.71 | 0.17 | 1.87 | 247.91 | 0.00 | 14 | 5021 | 20 / 10 |
| mlx | 2 GiB | finished | 266.40 | 264.44 | 1.70 | 0.17 | 1.87 | 264.47 | 0.00 | 14 | 5021 | 20 / 10 |
| gguf | 8 GiB | finished | 115.02 | 113.45 | 1.37 | 0.14 | 1.50 | 113.47 | 0.00 | 11 | 1928 | 20 / 10 |
| gguf | 2 GiB | finished | 109.50 | 107.73 | 1.55 | 0.16 | 1.71 | 107.75 | 0.00 | 11 | 1928 | 20 / 10 |

| Modèle | Épreuve | Statut | Runner | s | RAM min. % | Swap GiB | GPU GiB | Score |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| lfm2.5:24b | load-4k | finished | llamacpp | 14.21 | 17 | 1.97 | 14.39 | False |
| lfm2.5:24b | cache-long | finished | llamacpp | 85.04 | 16 | 1.97 | 15.27 | invalid JSON schema |
| gemma4:26b-a4b | load-4k | finished | mlx | 12.27 | 25 | 4.72 | 15.71 | True |
| gemma4:26b-a4b | cache-long | finished | mlx | 111.55 | 15 | 4.40 | 16.94 | 3/3 |
| inkling2-mini-iq4-nl:latest | load-4k | finished | llamacpp | 12.11 | 24 | 3.57 | 15.07 | False |
| inkling2-mini-iq4-nl:latest | cache-long | memory_pressure_guard | — | 6.09 | 8 | 3.75 | 17.04 | — |
