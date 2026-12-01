# Benchmark protocol and observed configuration

[Français](protocol.md) | English

## Hardware and Ollama settings

Final observed configuration:

```ini
OLLAMA_CONTEXT_LENGTH=32768
OLLAMA_NUM_PARALLEL=1
OLLAMA_MAX_LOADED_MODELS=1
OLLAMA_FLASH_ATTENTION=true
OLLAMA_KV_CACHE_TYPE=q8_0
OLLAMA_IGPU_ENABLE=1
OLLAMA_VULKAN=1
```

Linux kernel parameter: `ttm.pages_limit=6291456` (4 KiB pages, 24 GiB limit). These settings describe the experimental machine, not a universal recipe. Do not apply them without checking the hardware, kernel, driver compatibility and memory pressure. The private service address was replaced by a loopback address in the published scripts.

Tested context allocations: 4096, 8192, 16384, 32768. Gemma with Flash Attention and Q8 KV cache: 31.07, 30.79, 30.31 and 30.53 tokens/s on the same short prompt. The allocated context is not necessarily filled. Console excerpts show KV buffers at 4K FP16/Q8, 16K and 32K.

## Benchmarks

- **LRU:** Python generation with five requested unit tests; 4K context for the initial comparisons. Some evaluations are based on code inspection rather than execution. Prompt: [prompts/lru.txt](../prompts/lru.txt).
- **Long context:** 500 Python functions, three incorrect operators, JSON response requested. Original corpus: [prompts/long-context.txt](../prompts/long-context.txt). Run from the repository root with `ollama run MODEL --verbose --think=false "$(cat prompts/long-context.txt)"` and a configured 32K context.
- **BugFix:** task queue, code-only response. Transcribed [prompt](../prompts/bugfix.txt), [original prompt](../prompts/bugfix-original.txt) and imported [historical script](../scripts/historical/run.py) are available. Ollama API `/api/generate`, num_ctx 32768, num_predict 2048, temperature 0, seed 42, think false. The independent test suites remain to be collected if available.
- **Tool calling:** five tool-selection requests with exact arguments; tools are not actually executed. JSON results contain the cases and responses. Imported [historical script](../scripts/historical/toolcalling.py).
- **Agentic V1:** two fixes in a small Python project, five tests. The [historical script](../scripts/historical/agentic.py) executes generated code on the host; do not reproduce without isolation.
- **Agentic V2/V3:** six modules, eight bugs, 20 visible tests; V3 adds 10 tests after the agent stops. Ollama API `/api/chat`, num_ctx 32768, num_predict 2048, temperature 0, seed 42, think false, up to 30 iterations, tools restricted to the project's file names. Tests run in Docker (network disabled, read-only mount, unprivileged user, 256 MiB RAM, one CPU, process limits and 30-second timeout). The final Ollama configuration loads only one model at a time. See [V2](../scripts/agentic_v2.py) and [V3](../scripts/agentic_v3.py).
- **V3 cloud reference:** Codex CLI 0.172.0, `gpt-5.6-luna`, `model_reasoning_effort=low`, ChatGPT authentication, user configuration ignored, ephemeral session, workspace-write sandbox, approval never, subagents disabled. Codex receives the same project and rules, using its native tools. Final source validation takes place in Docker with original and hidden tests restored. Hidden tests are not provided to the agent, but the V3 script remains on the machine: there is no guarantee of absolute inaccessibility to Codex.

The imported historical scripts preserve the earlier experimental implementation, with machine-specific values sanitized. They may still require their original directory layout and have not been validated after adaptation.

These benchmarks must not be regarded as a certification of security or general performance.
