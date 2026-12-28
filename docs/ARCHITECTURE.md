# memento-ci — Architecture

## 1. Architectural Overview

`memento-ci` (`v0.1.2`) is a zero-runtime-dependency CI diagnostics and contract-verification toolkit built solely on Python 3.11+ standard library modules (`dependencies = []`). It combines four focused utilities behind a typed Python API, a 6-subcommand CLI (`memento-ci`), and a stdio JSON-RPC 2.0 MCP server (`memento-ci-mcp`, `protocolVersion: 2026-07-28`):

1. **Causal Flight-Recorder Log Slicer (`blackbox.py`)**
2. **Markdown Doc-Tester (`doctester.py`)**
3. **Stoic Pre-Mortem CI Auditor (`memento.py`)**
4. **Boundary Input Synthesizer (`lupus.py`)**

## 2. Processing Pipeline Diagram

```text
+-----------------------------------------------------------------------------+
|                        memento-ci (Python 3.11+ stdlib)                     |
|                                                                             |
|  FlightEvent Stream  |  README / Docs Markdown  |  CI Config  |  Type Spec  |
|                                     |                                       |
|                                     v                                       |
|  [models.py]         Typed dataclasses (`FlightEvent`, reports & findings)  |
|                                     |                                       |
|         +-------------------+-------+-------+-------------------+           |
|         v                   v               v                   v           |
|  [blackbox.py]       [doctester.py]  [memento.py]        [lupus.py]         |
|  FlightRecorder      extract_fenced  run_premortem_audit synthesize_        |
|  slice_causal_window _blocks()       inject_failure_mode boundary_inputs()  |
|  reduce_repro_seq()  verify_markdown                     fuzz_callable()    |
|                      _contracts()                                           |
|         |                   |               |                   |           |
|         +-------------------+-------+-------+-------------------+           |
|                                     v                                       |
|  [cli.py]  slice-log | verify-docs | premortem |         [mcp_server.py]    |
|            synthesize-inputs | selftest | version         stdio JSON-RPC    |
+-----------------------------------------------------------------------------+
```

## 3. Source Module Map (`src/memento_ci/`)

| Module | Primary Responsibility | Key Contracts / Guarantees |
| :--- | :--- | :--- |
| `__init__.py` | Public SDK exports (`FlightEvent`, `slice_causal_window`, `run_premortem_audit`) | Typed (`py.typed`), clean public API |
| `models.py` | Dataclasses for events, slices, doc findings, and audit reports | JSON-serializable structured schemas |
| `blackbox.py` | `FlightRecorder`, `slice_causal_window`, `reduce_repro_sequence` | Delta-minimized failure traces |
| `doctester.py` | `extract_fenced_blocks`, `verify_markdown_contracts` | Detects drifted CLI commands in Markdown |
| `memento.py` | `run_premortem_audit`, `inject_failure_mode` | Deterministic CI resilience scoring |
| `lupus.py` | `synthesize_boundary_inputs`, `fuzz_callable` | Zero-dependency boundary input testing |
| `cli.py` | CLI entrypoint (`memento-ci`) | `slice-log`, `verify-docs`, `premortem`, `synthesize-inputs`, `selftest`, `version` |
| `mcp_server.py` | Stdio JSON-RPC 2.0 MCP server (`memento-ci-mcp`) | Protocol `2026-07-28`; bounded stdio framing |

## 4. Core Capabilities

1. **Causal Log Slicing (`blackbox.py`)**: Cuts 10,000-line CI logs down to the minimal causal window preceding `is_error=True` events (`max_context_before`), plus delta-minimized repro sequences.
2. **Markdown Contract Verification (`doctester.py`)**: Parses fenced code blocks and checks CLI commands against real command names to prevent README drift.
3. **Stoic Pre-Mortem Audit (`memento.py`)**: Evaluates CI configurations (`timeout_seconds`, `retries`, `lockfile`) against deterministic failure modes before builds break in production.
4. **Boundary Input Synthesis (`lupus.py`)**: Generates edge-case inputs (`min_val`, `max_val`, boundaries) and runs `fuzz_callable` without external fuzzing frameworks.

## 5. Core Design Invariants

1. **Zero Runtime Dependencies**: `pyproject.toml` declares `dependencies = []` — runs on Python 3.11+ stdlib alone.
2. **Strict Typing**: Configured with `mypy --strict` across `src/memento_ci`.
3. **Deterministic Outputs**: Identical `FlightEvent` streams, Markdown files, and CI configs always produce identical slices, findings, and synthesized inputs.
4. **Local-Only Privacy**: CI logs and configs never leave the runner or developer machine.

## 6. AIAG-VDA FMEA (Failure Mode and Effects Analysis)

| ID | Failure Mode | Potential Effect | S | O | D | RPN | Mitigation & Control |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| F1 | Log stream has no `is_error=True` event | Empty causal slice | 4 | 3 | 1 | 12 | Graceful empty/default slice handling in `blackbox.py` |
| F2 | Missing `timeout_seconds` in CI config | Hung CI runner / burned minutes | 7 | 3 | 1 | 21 | `run_premortem_audit` flags missing resilience controls |
| F3 | Stale CLI subcommand in README fence | Broken user onboarding | 5 | 4 | 1 | 20 | `verify_markdown_contracts` checks CLI references |
| F4 | Inverted `min_val > max_val` bounds | Invalid synthesized input set | 5 | 2 | 1 | 10 | Input validation in `synthesize_boundary_inputs` |
| F5 | Multi-host tracing expected | Out-of-scope deployment | 4 | 2 | 2 | 16 | Explicit non-goal under `When NOT to Use` |
| F6 | Binary coverage-guided fuzzing expected | Shallow mutation coverage | 5 | 2 | 2 | 20 | Explicit non-goal: use Atheris/AFL++ for binary fuzzing |

## 7. CLI & MCP Integration Surface

- **Self-Test**: `memento-ci selftest` verifies runtime health.
- **Doc Verification**: `memento-ci verify-docs README.md --cli-name memento-ci`.
- **Boundary Inputs**: `memento-ci synthesize-inputs int --min-val -5 --max-val 5`.
- **Log Slicing & Pre-Mortem**: `memento-ci slice-log` and `memento-ci premortem`.
- **Agent Integration**: Configure `memento-ci-mcp` (`protocolVersion: 2026-07-28`) in stdio MCP clients.

## 8. Verification & Quality Gates

- **Test Suite**: `pytest -q`
- **Lint & Strict Typing**: `ruff check` (`E`, `F`, `I`, `UP`, `B`, `SIM`) and `mypy --strict`
- **Runnable Example**: `python examples/quickstart.py`
- **Related Docs**: `docs/spec.md`, `docs/COMPETITIVE_RESEARCH.md`

## 9. Scope Boundaries

`memento-ci` is **not** a distributed tracing backend (like OpenTelemetry/Jaeger) and **not** a coverage-guided binary fuzzer. It targets deterministic unit and CI contract verification on a single runner.

## 10. Glossary

- **Causal Window**: Minimal sequence of events immediately preceding an error event.
- **Delta Minimization**: Reducing a repro sequence to the smallest subset that still triggers the failure.
- **Pre-Mortem Audit**: Proactive check of CI configuration for missing timeouts, retries, or lockfiles.

*Verified for `memento-ci` `v0.1.2` (`Apache-2.0` + Community Seed).*

## 11. Operational Notes

- Run `memento-ci verify-docs README.md --cli-name memento-ci` in pull-request CI to prevent CLI documentation drift.
- Run `memento-ci synthesize-inputs int --min-val -5 --max-val 5` to quickly cover boundary conditions without heavy fuzzing infrastructure.
- Configure `memento-ci-mcp` (`protocolVersion: 2026-07-28`) for local agent triage workflows.

## 12. Related Specifications

- Technical specification: `docs/spec.md`
- Competitive comparison: `docs/COMPETITIVE_RESEARCH.md`
