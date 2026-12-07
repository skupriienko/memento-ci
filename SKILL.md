---
name: pytest-blackbox-memento-ci
description: Zero-dependency CI flight-recorder causal log slicer, Markdown doc-tester, stoic pre-mortem failure-mode injector, and adversarial boundary input synthesizer with CLI and MCP 2026-07-28 stdio server.
---

# `pytest-blackbox-memento-ci`

Deterministic CI & testing resilience toolkit (`dependencies=[]`, Python 3.11+).

## CLI Usage

```bash
pytest-blackbox-memento-ci slice-log path/to/events.json --json
pytest-blackbox-memento-ci verify-docs README.md --cli-name pytest-blackbox-memento-ci --commands slice-log,verify-docs,premortem,synthesize-inputs,selftest,version --json
pytest-blackbox-memento-ci premortem path/to/ci_config.json --json
pytest-blackbox-memento-ci synthesize-inputs str --seed 7 --json
pytest-blackbox-memento-ci selftest --json
pytest-blackbox-memento-ci version --json
```

## MCP Server (`2026-07-28` stdio JSON-RPC 2.0)

Start via `pytest-blackbox-memento-ci-mcp` (4 MiB frame guard):
- `blackbox_slice_causal_log`: Extract minimal causal failure window from flight-recorder events.
- `blackbox_reduce_repro`: Reduce failing step sequence via delta-debugging.
- `doctester_verify_markdown`: Verify fenced code/CLI/JSON contracts in Markdown.
- `memento_premortem_audit`: Run stoic pre-mortem failure-mode audit on CI config.
- `lupus_synthesize_inputs`: Generate adversarial boundary inputs for `int`, `float`, `str`, `bool`, `list`, `dict`, `path`, `json`.
