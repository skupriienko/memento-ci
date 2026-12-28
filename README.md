# memento-ci

[![CI](https://github.com/skupriienko/memento-ci/actions/workflows/ci.yml/badge.svg)](https://github.com/skupriienko/memento-ci/actions/workflows/ci.yml)
![Version](https://img.shields.io/badge/version-0.1.1-blue.svg)
![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)
![Zero Dependencies](https://img.shields.io/badge/dependencies-0-brightgreen.svg)
![MCP 2026-07-28](https://img.shields.io/badge/MCP-2026--07--28-purple.svg)
![License: Apache-2.0](https://img.shields.io/badge/License-Apache--2.0-green.svg)

> Stop drowning in 10,000-line CI logs and stale README snippets: causal flight-recorder log slicer, Markdown doc-tester, stoic pre-mortem auditor, and boundary input synthesizer.

## The Problem

When a CI job fails, thousands of lines of noisy setup logs bury the three events that caused the crash, while stale Markdown examples silently rot. `memento-ci` slices flight-recorder logs to the minimal causal window, verifies fenced Markdown CLI/code contracts, audits CI configs against stoic failure modes, and synthesizes boundary inputs—with zero runtime dependencies.

## Installation

```bash
pip install -e . --no-build-isolation --no-deps
```

## Quickstart

Run the verified end-to-end example:

```bash
python examples/quickstart.py
```

```python
from memento_ci import FlightEvent, slice_causal_window, run_premortem_audit

events = [
    FlightEvent(seq=1, phase="init", component="boot", message="started", is_error=False),
    FlightEvent(seq=2, phase="parse", component="json", message="unexpected EOF", is_error=True),
]
sliced = slice_causal_window(events, max_context_before=2)
premortem = run_premortem_audit({"timeout_seconds": 300, "retries": 2, "lockfile": True})
```

## CLI & MCP Usage

```bash
memento-ci selftest
memento-ci verify-docs README.md --cli-name memento-ci
memento-ci synthesize-inputs int --min-val -5 --max-val 5
```

Stdio MCP server (`protocolVersion: 2026-07-28`):

```json
{
  "mcpServers": {
    "memento-ci": {
      "command": "memento-ci-mcp",
      "args": []
    }
  }
}
```

## Competitive Comparison Matrix

| Capability | `memento-ci` | `pytest-testmon` | Bazel | Pants | Launchable |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Causal flight-recorder log slicing | Built-in (`blackbox.py`) | No | No | No | Log analytics |
| Markdown CLI/code doc-tester | Built-in (`doctester.py`) | No | No | No | No |
| Stoic pre-mortem CI audit | Built-in (`memento.py`) | No | No | No | No |
| Boundary input synthesizer | Built-in (`lupus.py`) | No | No | No | No |
| Test impact selection | No | Line coverage | Dependency graph | Import graph | ML PTS |
| Runtime dependencies | `0` (pure stdlib) | `pytest` plugin | Java / C++ | Rust / Python | Hosted platform |
| Stdio MCP server | Built-in (`memento-ci-mcp`) | None | None | None | None |

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) and [docs/COMPETITIVE_RESEARCH.md](docs/COMPETITIVE_RESEARCH.md) for full profiles and verified citations.

## Technical Architecture & Specialist Reference

- **`blackbox.py`**: `FlightRecorder`, `slice_causal_window`, and `reduce_repro_sequence` for delta-minimized failure traces.
- **`doctester.py`**: `extract_fenced_blocks` and `verify_markdown_contracts` to catch drifted CLI commands in docs.
- **`memento.py`**: `run_premortem_audit` and `inject_failure_mode` for deterministic CI resilience scoring.
- **`lupus.py`**: `synthesize_boundary_inputs` and `fuzz_callable` for zero-dependency boundary testing.
- **`cli.py` & `mcp_server.py`**: 6 CLI subcommands (`slice-log`, `verify-docs`, `premortem`, `synthesize-inputs`, `selftest`, `version`) and stdio MCP server (`protocolVersion: 2026-07-28`).

See [`docs/spec.md`](docs/spec.md) for the full module and verification contract.

## When NOT to Use

Do not use `memento-ci` as a distributed tracing backend or coverage-guided binary fuzzer; it targets deterministic unit/CI contract verification rather than multi-host OpenTelemetry ingestion.

## Maintainer

Serhii Kupriienko (@skupriienko) — https://github.com/skupriienko · https://skupriienko.github.io/

## License

Licensed under **Apache-2.0** for open-source and **Community Seed** use. See [`LICENSE`](LICENSE) and [`LICENSE-COMMERCIAL.md`](LICENSE-COMMERCIAL.md).
