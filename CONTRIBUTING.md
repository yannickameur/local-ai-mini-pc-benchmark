# Contribute your benchmarks

English · [Français](CONTRIBUTING.fr.md)

BMAX is the reference machine for the founding challenge of running local AI on a mini-PC under €400 without a dedicated GPU. Other configurations help assess the benefit of spending more. Record what you actually measured. A single model and one benchmark are sufficient.

Community results are reported by their authors. Their format can be checked automatically. Project maintainers do not certify the reported performance.

## 1. Prepare and fork

Use a test machine with an adequate disk and memory margin for the artifact and context you choose. The guarded launcher is implemented for Linux with local Ollama and Docker. It offers CPU and Vulkan profiles. The archived Mac runner used Apple Silicon and Metal. On other platforms, submit equivalent manually recorded results using the schemas and document how you kept the same checks and Docker isolation. Windows, CUDA and ROCm are outside the guarded launcher's validated scope.

Install Git, GitHub CLI, Python 3.11 or newer, [Ollama](https://ollama.com/download) and Docker. Confirm Docker works locally. The Python dependency is for validation and reporting.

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

## 2. Inventory and select an artifact

Use your own stable machine ID. Multiple submissions can share an inventory if it represents the same physical configuration. Use a distinct campaign ID for each series of measurements.

```bash
export BENCH_HANDLE="$(gh api user --jq .login)"
export BENCH_MACHINE="mini-${BENCH_HANDLE,,}"
export BENCH_CAMPAIGN="test-${BENCH_HANDLE,,}-$(date +%Y%m%d)-1"
mkdir -p .bench-work/models
python scripts/benchmark.py inventory --machine "$BENCH_MACHINE" \
  --name "My mini-PC" --gpu-kind unknown \
  --file "data/machines/$BENCH_MACHINE.json"
```

Edit your hardware metadata with the actual GPU, RAM, driver and software versions. The initial Linux RAM value comes from `MemTotal`. If you want to disclose a purchase price, add the amount, currency, date, hardware covered and whether it is declared or documented. Use redacted evidence for a documented price. Leave the field absent if the price is unknown. A system budget and a purchase price are distinct.

The quick path uses the existing Qwen GGUF metadata. Use a dedicated store and fill it before benchmarking. Port 21434 is reserved for the guarded runs. Use another terminal only if necessary. Leave the shared Ollama service untouched.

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

Compare the full digest with [the catalogue artifact](data/artifacts/qwen-35-4b-gguf.json). If the registry tag has changed, create a new artifact file. For a new model, add one file under `data/models/` and one under `data/artifacts/`. For a new quantization or template, add an artifact that points to the existing model ID. Use an official model URL and record the precise tag or file source. A registry digest identifies a manifest. A GGUF SHA-256 identifies a file. The Linux launcher verifies Ollama manifest digests.

## 3. Run one benchmark

Choose the backend you can verify and a context with enough memory headroom. The example uses Vulkan. Use `--backend CPU` for the CPU profile. The launcher stops at the configured thresholds, records Linux memory, swap, PSI and temperatures exposed by supported sensors, and stops its private runner between attempts. For a known shared loopback Ollama endpoint, add `--shared-port PORT` to stop when it has a resident model.

```bash
python scripts/benchmark.py run --machine "$BENCH_MACHINE" \
  --contributor "$BENCH_HANDLE" --measured-by "$BENCH_HANDLE" \
  --contribution "$BENCH_CAMPAIGN" --models qwen-35-4b-gguf \
  --benchmarks tool-calling-v1 --context 4096 --backend Vulkan \
  --cache q8_0 --repeat 1 --store "$BENCH_STORE" --output .bench-work \
  --min-available-mib 2048 --swap-out-mib 128 --max-temperature-c 90
```

Append `--plan-only` to review the plan without inference. The list of runnable families and suite versions is in [the benchmark registry](data/benchmarks.json). Pass several artifact IDs or benchmark IDs separated by spaces. Use the same command and commit to resume. Review the reason for a guard stop before proceeding. Completed and recorded attempts are skipped. The archived nine-test BMAX BugFix score uses a separate suite from the common eight-test BugFix.

Generated Python is tested in Docker without networking, capabilities or host secrets, with a non-root user, read-only project mount, 256 MiB RAM, one CPU, 32 processes and a timeout. Hidden V3 tests are held out during resolution. Their source is public in this repository, so these checks alone cannot prove the absence of prior exposure.

## 4. Review, validate and open a PR

Review all files in the exported bundle and the effective runner settings. The `raw` directory stays local. Review and remove secrets, private email, IP addresses, hostnames, session names and hardware serials before publication. A measurement author's public GitHub handle is required. Add a public name only with consent. If the submitter and measurement author differ, retain both handles.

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

Stage new model and artifact files too if you added them. Fill out the PR template. Link the PR in the campaign if available. The generated site, tables and charts are built after merge. Keep the contribution PR limited to the data files.

Maintainers check schemas, IDs, evidence, units, scores, effective profiles, attribution and obvious private data. They review experimental comparability and may request a correction or an independent run. A merged PR or successful validation does not reproduce the measurements. The original source trails remain available in the machine directories. [Data format](docs/community-data.md) · [Common protocol](docs/machine-protocol.en.md) · [Fictional examples](examples/community/README.md)

The `measured_by` field is mandatory for every campaign, including reference campaigns. Null, empty or invalid handles fail validation. Never automatically substitute the submitter's handle for the measurement author's.
