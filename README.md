# Pytest Blackbox & Memento CI

CI resilience and testing toolkit: crash flight-recorder causal log slicer, Markdown doc-tester, Stoic pre-mortem auditor, and boundary fuzzer.

[![CI](https://github.com/skupriienko/pytest-blackbox-memento-ci/actions/workflows/ci.yml/badge.svg)](https://github.com/skupriienko/pytest-blackbox-memento-ci/actions/workflows/ci.yml) [![Python 3.11+](https://img.shields.io/badge/python-3.11+-3776AB.svg?logo=python&logoColor=white)](https://www.python.org/) [![Zero Dependencies](https://img.shields.io/badge/dependencies-0%20runtime-2ea44f.svg)](pyproject.toml) [![MCP 2026-07-28](https://img.shields.io/badge/MCP-2026--07--28-6f42c1.svg)](https://modelcontextprotocol.io/) [![License](https://img.shields.io/badge/license-Apache--2.0-blue.svg)](LICENSE) [![Try Live](https://img.shields.io/badge/Try%20Live-skupriienko.github.io%2F%23ai--lab-ff69b4.svg)](https://skupriienko.github.io/#ai-lab)

## Why It Exists & First-Principles Architecture

CI failures often bury the root-cause event inside megabytes of noisy logs, while README examples silently rot. `pytest-blackbox-memento-ci` pairs a ring-buffer flight-recorder causal log slicer (with `ddmin` repro reduction) with a Markdown fenced-block doc-tester, a Stoic pre-mortem CI config auditor, and an adversarial boundary input synthesizer.

| Module | Responsibility |
| :--- | :--- |
| `blackbox.py` | Flight-recorder ring buffer, causal log slicer, and `ddmin` repro reducer |
| `doctester.py` | Markdown fenced code-block and CLI contract verifier |
| `memento.py` | Stoic pre-mortem CI failure-mode auditor and fault injector |
| `lupus.py` | Adversarial boundary input synthesizer and target fuzzer |
| `cli.py` | CLI with `slice-log`, `verify-docs`, `premortem`, `synthesize-inputs`, `selftest`, and `version` |
| `mcp_server.py` | Stdio JSON-RPC 2.0 MCP server (`2026-07-28`) |

## Installation

```bash
pip install "git+https://github.com/skupriienko/pytest-blackbox-memento-ci.git"
```

## CLI Quickstart

```bash
python -m pytest_blackbox_memento_ci.cli slice-log events.json --max-context 5 --json
python -m pytest_blackbox_memento_ci.cli verify-docs README.md --json
python -m pytest_blackbox_memento_ci.cli premortem ci_config.json --json
python -m pytest_blackbox_memento_ci.cli selftest
```

## Python API Quickstart

```python
from pytest_blackbox_memento_ci import (
    FlightRecorder,
    FlightEvent,
    FAILURE_MODES,
)

rec = FlightRecorder(capacity=64)
print(len(FAILURE_MODES))
```

## MCP Server Configuration

`pytest-blackbox-memento-ci` ships a zero-dependency stdio JSON-RPC 2.0 MCP server (`2026-07-28`) exposing: `blackbox_slice_causal_log`, `blackbox_reduce_repro`, `doctester_verify_markdown`, `memento_premortem_audit`, `lupus_synthesize_inputs`.

```json
{
  "mcpServers": {
    "pytest-blackbox-memento-ci": {
      "command": "pytest-blackbox-memento-ci-mcp",
      "args": []
    }
  }
}
```

## License

Licensed under **Apache-2.0** (see [LICENSE](LICENSE)).

- **Community Seed Tier:** Free for individuals, open-source projects, and organizations with `<200 employees` and `<$10M` annual revenue.
- **Commercial & Enterprise SLA:** Organizations exceeding those thresholds or requiring priority support, custom integrations, or compliance SLAs should review [LICENSE-COMMERCIAL.md](LICENSE-COMMERCIAL.md).
