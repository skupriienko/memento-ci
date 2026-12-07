# `pytest-blackbox-memento-ci`

Zero-dependency Python toolkit combining four CI & testing capabilities:

1. **Pytest-Blackbox (`blackbox.py`)**: Ring-buffer flight recorder, causal log slicer, and 1-minimal delta-debugging reproducer reducer.
2. **Markdown Doc-Tester (`doctester.py`)**: Fenced Markdown code/CLI/JSON contract verifier.
3. **Memento Mori (`memento.py`)**: Stoic pre-mortem CI failure-mode auditor and deterministic fault injector.
4. **Lupus (`lupus.py`)**: Adversarial boundary input synthesizer and target fuzzer.

## CLI Usage

```bash
pytest-blackbox-memento-ci slice-log path/to/events.json --json
pytest-blackbox-memento-ci verify-docs README.md --cli-name pytest-blackbox-memento-ci --commands slice-log,verify-docs,premortem,synthesize-inputs,selftest,version --json
pytest-blackbox-memento-ci premortem path/to/ci_config.json --json
pytest-blackbox-memento-ci synthesize-inputs int --min 0 --max 100 --seed 42 --json
pytest-blackbox-memento-ci selftest --json
pytest-blackbox-memento-ci version --json
```

## MCP Server (`2026-07-28` stdio JSON-RPC 2.0)

Start via `pytest-blackbox-memento-ci-mcp` (4 MiB payload guard).

Tools:
- `blackbox_slice_causal_log`: Slice flight-recorder events to the minimal causal window leading to failure.
- `blackbox_reduce_repro`: Delta-debug a step sequence to a 1-minimal failing reproducer using a deterministic failure pattern.
- `doctester_verify_markdown`: Verify fenced bash/python/json blocks in Markdown files against CLI & syntax contracts.
- `memento_premortem_audit`: Audit CI configuration against stoic pre-mortem failure modes.
- `lupus_synthesize_inputs`: Synthesize adversarial boundary inputs for typed parameters.
