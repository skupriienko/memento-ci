# Technical Specification — `memento-ci` (`v0.1.1`)

## 1. Purpose & Scope
`memento-ci` (formerly `pytest-blackbox-memento-ci`) is a zero-dependency CI resilience and testing toolkit providing causal flight-recorder log slicing, Markdown code-block contract verification, stoic pre-mortem CI configuration auditing, and adversarial boundary input synthesis.

## 2. Package Layout
- `src/memento_ci/__init__.py` — Public API exports (`__version__ = "0.1.1"`).
- `src/memento_ci/blackbox.py` — `FlightRecorder`, `slice_causal_window`, `reduce_repro_sequence`.
- `src/memento_ci/doctester.py` — `extract_fenced_blocks`, `verify_markdown_contracts`.
- `src/memento_ci/memento.py` — `FAILURE_MODES`, `InjectedFailureError`, `inject_failure_mode`, `run_premortem_audit`.
- `src/memento_ci/lupus.py` — `SUPPORTED_TYPES`, `synthesize_boundary_inputs`, `fuzz_callable`.
- `src/memento_ci/models.py` — Dataclasses (`FlightEvent`, `CausalSliceResult`, `DocBlock`, `DocFinding`, `DocContractReport`, `FailureMode`, `PremortemFinding`, `PremortemReport`, `BoundaryCase`, `FuzzOutcome`, `FuzzReport`).
- `src/memento_ci/cli.py` — CLI entrypoint (`memento-ci`) with subcommands: `slice-log`, `verify-docs`, `premortem`, `synthesize-inputs`, `selftest`, `version`.
- `src/memento_ci/mcp_server.py` — Stdio JSON-RPC 2.0 MCP server (`memento-ci-mcp`, `protocolVersion: "2026-07-28"`).

## 3. Verification Contract
- Unit, integration, property, fuzz, and mutation tests in `tests/` (`pytest -q`).
- Runnable end-to-end verification in `examples/quickstart.py`.
