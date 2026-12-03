# Participer au benchmark

Français · [English](CONTRIBUTING.md)

Le BMAX est la référence du défi fondateur, qui consiste à mesurer les capacités de l’IA locale sur un mini-PC à moins de 400 €, sans GPU dédié. Les autres configurations servent à mesurer les gains d’un investissement supplémentaire. Un modèle et une seule épreuve suffisent pour contribuer.

Les résultats communautaires sont déclarés par leurs auteurs. Leur format peut être contrôlé automatiquement, mais leurs performances ne sont pas certifiées par les mainteneurs du projet.

## 1. Préparer la machine et créer un fork

Choisir une machine de test avec assez de stockage et une marge mémoire adaptée au modèle et à la fenêtre de contexte. Le lanceur surveillé est prévu pour Linux avec Ollama local et Docker. Il propose des profils CPU et Vulkan. Le lanceur Mac archivé utilisait Apple Silicon et Metal. Sur une autre plateforme, soumettre des mesures équivalentes selon les schémas et documenter les contrôles et l’isolation Docker. Windows, CUDA et ROCm sortent du périmètre validé du lanceur surveillé.

Installer Git, GitHub CLI, Python 3.11 ou plus récent, [Ollama](https://ollama.com/download) et Docker. Vérifier que Docker répond localement. La dépendance Python sert à valider et à générer les rapports.

```bash
gh auth login
gh repo fork yannickameur/local-ai-mini-pc-benchmark --clone
cd local-ai-mini-pc-benchmark
git switch -c my-first-benchmark
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-community.txt
docker pull python:3.12-slim
```

## 2. Inventorier la machine et choisir un artefact

Utiliser un identifiant stable pour la machine et un identifiant inédit pour chaque campagne. Plusieurs campagnes peuvent partager un inventaire si elles désignent la même configuration matérielle.

```bash
export BENCH_HANDLE="$(gh api user --jq .login)"
export BENCH_MACHINE="mini-${BENCH_HANDLE,,}"
export BENCH_CAMPAIGN="test-${BENCH_HANDLE,,}-$(date +%Y%m%d)-1"
mkdir -p .bench-work/models
python scripts/benchmark.py inventory --machine "$BENCH_MACHINE" \
  --name "Mon mini-PC" --gpu-kind unknown \
  --file "data/machines/$BENCH_MACHINE.json"
```

Compléter les caractéristiques effectives du GPU, de la RAM, du pilote et des logiciels. La RAM initiale provient de `MemTotal` sous Linux. Pour publier un prix d’achat facultatif, saisir le montant, la devise, la date, le périmètre matériel et le statut déclaré ou documenté. Pour un prix documenté, joindre une preuve expurgée. Un prix inconnu reste absent. Le budget du défi et le prix d’achat sont deux informations distinctes.

Le parcours rapide utilise l’artefact Qwen GGUF du catalogue. Préparer un stockage dédié avant les essais. Le port 21434 est réservé aux essais surveillés. Le service Ollama partagé reste en fonctionnement.

```bash
export BENCH_STORE="$PWD/.bench-work/models"
OLLAMA_MODELS="$BENCH_STORE" OLLAMA_HOST=127.0.0.1:21433 ollama serve > .bench-work/setup.log 2>&1 &
setup_pid=$!
while ! curl -fsS http://127.0.0.1:21433/api/version >/dev/null 2>&1; do
  kill -0 "$setup_pid" || break
  sleep 1
done
OLLAMA_HOST=127.0.0.1:21433 ollama pull qwen3.5:4b
curl -fsS http://127.0.0.1:21433/api/tags | python -m json.tool
kill "$setup_pid"
wait "$setup_pid" 2>/dev/null || true
```

Comparer l’empreinte complète avec [l’artefact du catalogue](data/artifacts/qwen-35-4b-gguf.json). Si le tag a changé, créer un fichier d’artefact. Pour un nouveau modèle, ajouter un fichier sous `data/models/` et un autre sous `data/artifacts/`. Pour une autre quantification ou un autre template, pointer vers l’identifiant du modèle existant. Indiquer l’URL officielle du modèle et la source précise du tag ou du fichier. Une empreinte du registre identifie un manifeste. Le SHA-256 du GGUF identifie un fichier. Le lanceur Linux vérifie les empreintes des manifestes Ollama.

## 3. Lancer une épreuve

Choisir un backend que l’on peut vérifier et un contexte avec une marge mémoire suffisante. L’exemple utilise Vulkan. L’option `--backend CPU` demande le profil CPU. Le lanceur surveille la RAM, le swap, PSI et les capteurs de température pris en charge, applique les seuils et décharge son runner privé entre les essais. Ajouter `--shared-port PORT` si un serveur Ollama partagé en boucle locale doit aussi être surveillé.

```bash
python scripts/benchmark.py run --machine "$BENCH_MACHINE" \
  --contributor "$BENCH_HANDLE" --measured-by "$BENCH_HANDLE" \
  --contribution "$BENCH_CAMPAIGN" --models qwen-35-4b-gguf \
  --benchmarks tool-calling-v1 --context 4096 --backend Vulkan \
  --cache q8_0 --repeat 1 --store "$BENCH_STORE" --output .bench-work \
  --min-available-mib 2048 --swap-out-mib 128 --max-temperature-c 90
```

Ajouter `--plan-only` pour voir le plan sans inférence. Les familles et versions figurent dans [le registre des épreuves](data/benchmarks.json). Passer plusieurs artefacts ou plusieurs épreuves séparés par des espaces. Reprendre avec la même commande et le même commit. Examiner la cause d’un arrêt avant de poursuivre. Les tentatives déjà enregistrées sont ignorées à la reprise. La suite historique BugFix BMAX de neuf tests reste distincte de la suite commune de huit tests.

Les validations de code généré utilisent Docker sans réseau, sans capacités ni secrets de l’hôte, avec un utilisateur non privilégié, un montage en lecture seule, 256 Mio de RAM, un CPU, 32 processus et un délai d’exécution. Les tests cachés V3 restent hors de l’espace accessible à l’agent pendant la résolution. Leur code est public dans le dépôt. Ces tests seuls ne prouvent donc pas l’absence d’exposition préalable.

## 4. Relire, valider et ouvrir une Pull Request

Relire les fichiers du dossier exporté et vérifier les réglages effectifs du runner. Le dossier `raw` reste local. Retirer les secrets, adresses électroniques privées, IP, hostnames, noms de session et numéros de série. Renseigner le pseudo GitHub public de l’auteur des mesures. Ajouter un nom public uniquement avec son consentement. Indiquer les deux pseudos si la personne qui soumet la PR diffère de celle qui a réalisé les essais.

```bash
cp -a ".bench-work/$BENCH_CAMPAIGN/bundle/data/." data/
python scripts/validate_contributions.py
python scripts/generate_community_reports.py --output .bench-work/site
git status --short
git add "data/machines/$BENCH_MACHINE.json" "data/campaigns/$BENCH_CAMPAIGN.json" "data/evidence/$BENCH_CAMPAIGN"
git commit -m "benchmark: add $BENCH_CAMPAIGN"
git push -u origin HEAD
gh pr create --repo yannickameur/local-ai-mini-pc-benchmark --base main --head "$BENCH_HANDLE:$(git branch --show-current)"
```

Ajouter au commit les fichiers de modèle et d’artefact créés. Remplir le modèle de PR. Indiquer son lien dans la campagne quand il est disponible. Les tableaux et graphiques sont générés après fusion. Limiter la PR de résultats aux fichiers de données.

Les mainteneurs contrôlent les schémas, identifiants, preuves, unités, scores, profils effectifs, attributions et données privées évidentes. Ils examinent la comparabilité expérimentale et peuvent demander une correction ou un nouvel essai. La conformité du fichier et la fusion de la PR ne constituent pas une reproduction expérimentale. Les preuves d’origine restent accessibles dans les dossiers des machines. [Format des données](docs/community-data.md) · [Protocole commun](docs/machine-protocol.md) · [Exemples fictifs](examples/community/README.md)

Le champ `measured_by` est obligatoire pour toute campagne, y compris les campagnes de référence. Une valeur nulle, vide ou un pseudo invalide bloque la validation. Ne pas substituer automatiquement le pseudo du déposant à celui de l'auteur des mesures.
