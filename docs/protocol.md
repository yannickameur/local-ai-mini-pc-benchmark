# Protocole et configuration observée

Français | [English](protocol.en.md)

## Paramètres matériels et Ollama

Configuration finale observée :

```ini
OLLAMA_CONTEXT_LENGTH=32768
OLLAMA_NUM_PARALLEL=1
OLLAMA_MAX_LOADED_MODELS=1
OLLAMA_FLASH_ATTENTION=true
OLLAMA_KV_CACHE_TYPE=q8_0
OLLAMA_IGPU_ENABLE=1
OLLAMA_VULKAN=1
```

Paramètre du noyau Linux : `ttm.pages_limit=6291456` (pages de 4 Kio, limite de 24 Gio). Les réglages sont ceux de la machine expérimentale, pas une recette universelle. Ne pas les appliquer sans vérifier matériel, noyau, compatibilité du pilote et pression mémoire. Adresse de service privée remplacée par une adresse locale dans les scripts publiables.

Contexte testé : 4096, 8192, 16384, 32768. Gemma Flash Attention + KV Q8 : 31,07 ; 30,79 ; 30,31 ; 30,53 tokens/s sur le même prompt court. Le contexte alloué n'est pas nécessairement rempli. Les extraits console montrent les buffers KV à 4K FP16/Q8, 16K et 32K.

## Épreuves

- LRU : génération Python avec cinq tests demandés, contexte 4K pour les comparaisons initiales. Une partie des évaluations repose sur lecture du code et non sur exécution. Le prompt est dans `prompts/lru.txt`.
- Contexte long : 500 fonctions Python, 3 opérateurs incorrects, réponse JSON demandée. Corpus original dans `prompts/long-context.txt`. Exécution `ollama run MODEL --verbose --think=false "$(cat prompts/long-context.txt)"` avec contexte 32K configuré.
- BugFix : file de tâches, réponse code seul. [Prompt retranscrit](../prompts/bugfix.txt) et [prompt original](../prompts/bugfix-original.txt) disponibles. API Ollama `/api/generate`, num_ctx 32768, num_predict 2048, température 0, seed 42, think false. Le [script historique importé](../scripts/historical/run.py) est disponible ; seuls les tests indépendants restent à récupérer, si disponibles.
- Tool calling : 5 demandes de sélection d'outils, arguments exacts ; aucune exécution effective d'outil. Les JSON contiennent les cas et les réponses. [Script historique importé](../scripts/historical/toolcalling.py).
- Agentic V1 : deux corrections sur un mini-projet Python, cinq tests. Le [script historique](../scripts/historical/agentic.py) exécute du code généré sur l'hôte ; ne pas reproduire sans isolation.
- Agentic V2/V3 : 6 modules, 8 anomalies, 20 tests visibles ; V3 ajoute 10 tests après résolution. API Ollama `/api/chat`, num_ctx 32768, num_predict 2048, température 0, seed 42, think false, 30 itérations maximum, outils restreints aux noms de fichiers du projet. Exécution de tests avec Docker (réseau désactivé, montage en lecture seule, utilisateur non privilégié, 256 Mio, 1 CPU, limites de processus, délai de 30 secondes). La configuration finale d'Ollama ne charge qu'un modèle à la fois. Voir les scripts [V2](../scripts/agentic_v2.py) et [V3](../scripts/agentic_v3.py).
- Référence cloud V3 : Codex CLI 0.172.0, `gpt-5.6-luna`, `model_reasoning_effort=low`, authentification ChatGPT, configuration utilisateur ignorée, session éphémère, sandbox workspace-write, approbation never, sous-agents désactivés. Le même projet et les mêmes règles sont donnés à Codex, avec ses outils natifs. Validation finale des sources dans Docker, en réinjectant les tests originaux et cachés. Les tests cachés ne sont pas transmis à l'agent, mais le script V3 restait sur la machine : pas d'assurance d'inaccessibilité absolue à Codex.

Les scripts historiques importés conservent les implémentations expérimentales antérieures, avec anonymisation des valeurs propres à la machine. Ils peuvent encore nécessiter leur organisation de répertoires d'origine et n'ont pas été validés après adaptation.

Les benchmarks ne doivent pas être considérés comme une certification de sécurité ou de performance générale.
