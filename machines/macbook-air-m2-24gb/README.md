# MacBook Air M2 (2022), 24 Gio

Français | [English](README.en.md)

Mac14,2, Apple M2 ARM64, 8 cœurs CPU (4 performance et 4 efficacité), 10 cœurs GPU, 24 Gio unifiés et SSD de 1 To. macOS 27.2.1 (26B131), Darwin 27.2.0, Ollama 0.40.19, Python 3.9.6 et Docker Desktop 29.10.1 (VM Linux ARM64). Inventaire effectué sur secteur, mode économie d’énergie désactivé. Le refroidissement passif peut limiter le débit sous charge prolongée. Le relevé initial de `pmset` ne signalait aucun avertissement thermique et ne permet pas de mesurer une baisse de fréquence. [Fiche technique Apple](https://support.apple.com/en-us/111867)

## Configuration et résultats

- [Qualification Metal et tuning préalable](apple-silicon.md).
- [Inventaire JSON](hardware.json) et [configuration observée](configuration.json).
- [Matrice Jarvis](historical-matrix.csv) et [suivi des 56 combinaisons](results/campaign-state.json).
- [Mesures individuelles](results/runs.csv), [agrégats JSON](results/summary.json), [journaux et réponses](results/data), [mesures mémoire](results/memory.csv) et [graphiques](charts).
- [Comparaison](../../docs/comparison.md).

La campagne utilise des requêtes locales séquentielles, avec un contexte de 4 096 pour le LRU et de 32 768 pour les autres épreuves. Qwen a utilisé MLX sur GPU, avec des poids safetensors NVFP4. Les archives Jarvis ne donnent pas son empreinte. Le serveur initial a conservé ses réglages. La qualification a vérifié les options de démarrage Flash Attention et cache Q8 sur des instances temporaires. Leur effet dans le runner MLX n’a pas été établi. Les résultats indiquent le profil utilisé.

## Reproduction

Depuis la racine, avec Ollama local sur le port 11434, Docker et l’image `python:3.12-slim` disponibles.

```bash
python3 scripts/run_macos_campaign.py --plan-only
python3 scripts/run_macos_campaign.py --historical-only
python3 scripts/run_macos_campaign.py
python3 scripts/summarize_macos.py
python3 scripts/chart_macos.py
```

Le rendu des graphiques nécessite Matplotlib. Chaque tentative a son propre dossier. Une exécution à partir d’un modèle déchargé conserve éventuellement le cache disque du système. La colonne `phase_requested` indique l’état demandé. Les résultats bruts incluent la durée de chargement pour contrôler l’état observé. Les durées de l’inférence et du run complet sont renseignées séparément.

Les tests Python s’exécutent dans la VM Docker avec réseau désactivé, montage en lecture seule et limites historiques. V1 conserve le projet et les cinq tests historiques avec un lanceur Docker. BugFix utilise une nouvelle suite indépendante de huit cas. Les appels structurés de Tool Calling sont évalués sans exécuter d’outil. Le corpus de contexte long est celui de Jarvis. Le score automatique utilise les trois expressions établies et signale séparément l’usage de balises Markdown.

La qualification retient une marge de 3 Gio sous la recommandation Metal, soit un seuil de 15 848 439 808 octets pour les poids. Une épreuve bloquée par ce seuil reste sans mesure de compatibilité. Le système de suivi interrompt la campagne sous 15 % à l’indicateur de mémoire de `memory_pressure -Q`, en cas de plafond de vitesse CPU signalé ou sous 30 Gio d’espace libre. L’indicateur macOS n’est ni l’équivalent de `MemAvailable` ni celui du PSI Linux. Les lignes `vm_stat` incluent la vraie taille de page. Les compteurs de swap sont cumulatifs, alors que `vm.swapusage` montre le volume occupé au moment du relevé. La puissance et la fréquence GPU ne sont pas mesurées.

[Campagne complémentaire · V3, MLX et GGUF, mémoire et cache](advanced/README.md)
