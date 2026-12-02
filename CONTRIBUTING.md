# Contributing benchmark measurements

Add a machine under `machines/<machine-id>/` and link to it from both root READMEs. A pull request should include the hardware inventory, benchmark configuration, individual runs, a machine-readable summary, and a description of the machine's results in French and English.

Reuse the published fixtures where possible. Record the exact model identifier, digest, quantization, runner, context, prompt provenance, evaluation criteria and sandbox image. Describe cold and warm runs, timeouts, memory definitions, and any changes affecting comparability. Preserve failed attempts and distinguish missing data from measured zero. Report unavailable metadata explicitly.

Use local Ollama for local inference. Evaluate generated Python inside a resource-limited, network-disabled sandbox. Keep hidden tests outside the agent's workspace during resolution. Review raw outputs before publication and remove secrets, private addresses and personal identifiers. Preserve historical paths and data and submit changes under the repository's MIT license.

[Common machine protocol](docs/machine-protocol.en.md) · [Protocole commun](docs/machine-protocol.md)
