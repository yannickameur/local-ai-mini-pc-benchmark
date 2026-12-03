# Common protocol for a new machine

[Français](machine-protocol.md) · English

1. Create a directory for each machine and campaign. Record hardware, OS, driver, runtime version, memory and swap, runtime and sandbox settings, and initial state. Record relevant competing processes and available storage. Record a reboot only when observed.
2. Record artifact name, digest, size, format and quantization. Preserve the original prompts, settings and tests. Version the protocol and document adaptations, including context windows and reference suites.
3. Run one model at a time on a local service. Unload between repetitions, record cache state and alternate variants across at least three repetitions where feasible. Verify effective runner settings in logs and measure actual input tokens.
4. Isolate generated code. For Agentic V3, preserve network-disabled, capability-free, read-only Docker with a non-root user and CPU, memory and PID limits. Keep hidden tests outside the model context and validate independently.
5. Establish memory and thermal thresholds before running. Qualify large models progressively. Stop at guard thresholds and mark the remaining steps. Preserve incorrect outputs and timeouts.
6. Archive per-request metrics and timestamps. Separate wall time, load, prefill, decode, cache, tool calls and Docker timing. Keep overlapping clocks separate. Report median, range and sample count, and document version and platform differences that limit inference.
7. Publish scrubbed raw data, scripts, bilingual summaries and charts through a pull request. Verify historical files remain intact. [Contribution guide](../CONTRIBUTING.md)

The [BMAX execution protocol](../machines/bmax-b8a-pro/final/README.en.md) specifies Linux guardrails, runner isolation and how to resume from saved results.

BMAX anchors the sub-€400 challenge without a dedicated graphics card. Record optional purchase prices with their scope and provenance. Contributions follow the [v1 data format](community-data.md) and its validation checks.
