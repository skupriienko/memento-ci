# memento-ci — Competitive Research

## Executive Summary

CI optimization and reliability tools generally focus on **test impact analysis and selective execution** (**`pytest-testmon`**, **Bazel**, **Pants**, **Turborepo**) or **ML-driven predictive test selection** (**Launchable**, **Meta PTS**, **Google TAP**).

While those systems speed up *which* tests run, they do not solve the post-failure and drift problems developers hit daily: **slicing 10,000-line CI logs to the minimal causal window**, **verifying Markdown README CLI snippets**, **running stoic pre-mortem audits on CI configs**, and **synthesizing zero-dependency boundary inputs**. `memento-ci` (`v0.1.2`) bundles those four deterministic checks into one pure-stdlib Python CLI and stdio MCP server.

## Key Research Findings

1. **ML Test Prioritization Depends Heavily on Training Data Volume**: A systematic benchmark (*Peking University*, arXiv:2311.13413) evaluating 11 ML-based test-case prioritization techniques found performance swings are driven primarily by available historical training data rather than code evolution alone (https://arxiv.org/abs/2311.13413).
2. **Targeted Test Selection Cuts CI Suites Without Heavy Coverage Maps**: Recent industrial research on Targeted Test Selection showed that lightweight commit representations can filter suites down to ~15% while maintaining >95% fault-detection recall (https://arxiv.org/abs/2509.00001).
3. **`pytest-testmon` Accelerates Python Test Suites via Line Coverage**: Open-source `pytest-testmon` tracks executed lines in `.testmondata` to run only tests impacted by local edits (https://testmon.org/).
4. **Hermetic Build Systems Guarantee Deterministic Skipping**: **Bazel** and **Pants** build strict dependency graphs with content-addressable hashing so unchanged targets are never re-tested (https://bazel.build/, https://www.pantsbuild.org/).
5. **JS/TS Monorepos Rely on Hash-Based Task Caching**: **Turborepo** caches lint, build, and test task outputs across package graphs via `turbo.json` (https://turborepo.dev/).
6. **Hosted Predictive Test Selection Targets Enterprise CI**: **Launchable** applies historical ML models to rank tests for any given PR across GitHub Actions, GitLab CI, and Jenkins (https://www.launchableinc.com/).

## Competitor Profiles

### 1. `pytest-testmon` (OSS)
- **Category**: Open-source Python Test Impact Analysis plugin (https://testmon.org/).
- **Strengths**: Dynamically maps executed code lines to tests so local edits skip unrelated tests.
- **Limitations**: Solves *test selection*, not CI log slicing, Markdown contract verification, pre-mortem config auditing, or boundary input synthesis.

### 2. Bazel
- **Category**: Polyglot hermetic build & test system (https://bazel.build/).
- **Strengths**: Content-addressable dependency graph with local and remote caching across C++, Java, Python, and Go.
- **Limitations**: High migration and BUILD-file maintenance overhead; does not slice failure logs or verify README CLI contracts.

### 3. Pants
- **Category**: Scalable monorepo build system for Python, Go, and JVM (https://www.pantsbuild.org/).
- **Strengths**: Static import analysis gives Bazel-like incremental test execution with less boilerplate for Python repositories.
- **Limitations**: Focuses on build/test orchestration rather than post-failure causal log slicing or boundary fuzzing.

### 4. Turborepo
- **Category**: High-performance JS/TS monorepo task orchestrator (https://turborepo.dev/).
- **Strengths**: Fast package-hash caching and `turbo query` task-graph introspection.
- **Limitations**: JavaScript/TypeScript focused; unrelated to Python flight-recorder slicing or Markdown CLI verification.

### 5. Launchable
- **Category**: Commercial Predictive Test Selection platform (https://www.launchableinc.com/).
- **Strengths**: ML-driven test subset selection and historical analytics integrated across major CI providers.
- **Limitations**: Commercial hosted service requiring historical telemetry upload; does not provide zero-dependency local pre-mortem audits or MCP tools.

### 6. OpenTelemetry / Jaeger (Distributed Tracing)
- **Category**: Open-source distributed tracing ecosystem (https://opentelemetry.io/).
- **Strengths**: End-to-end multi-host span collection, context propagation, and production observability.
- **Limitations**: Heavy infrastructure footprint overkill for slicing a single CI job's event log locally.

## Multi-Dimensional Comparison Matrix

| Dimension | `memento-ci` | `pytest-testmon` | Bazel | Pants | Launchable | OpenTelemetry |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Primary Job** | Log slice, doctest, pre-mortem & fuzz | Line-based TIA | Hermetic build | Monorepo build | ML test select | Distributed tracing |
| **Causal Log Slicing** | Built-in (`blackbox.py`) | No | No | No | Log analytics | Span queries |
| **Markdown CLI Doc-Tester** | Built-in (`doctester.py`) | No | No | No | No | No |
| **Stoic Pre-Mortem CI Audit** | Built-in (`memento.py`) | No | No | No | No | No |
| **Boundary Input Synthesizer** | Built-in (`lupus.py`) | No | No | No | No | No |
| **Incremental Test Selection** | No | Line coverage | Target graph | Import graph | ML PTS | No |
| **Runtime Dependencies** | `0` (pure stdlib) | `pytest` plugin | Java / C++ | Rust / Python | Hosted platform | Collectors + DB |
| **Stdio MCP Server** | Built-in (`2026-07-28`) | None | None | None | None | None |
| **Offline / Zero Egress** | Yes (100% local) | Yes | Yes | Yes | No (cloud) | Self-hosted |
| **License / Cost** | Apache-2.0 / Comm. | AGPL / MIT-alt | Apache-2.0 | Apache-2.0 | Commercial | Apache-2.0 |

## Architectural Differentiators

- **Four CI Hygiene Primitives in One Pure-Stdlib Package**: Bundles causal log slicing, Markdown contract testing, CI pre-mortem auditing, and boundary input synthesis without external dependencies.
- **Zero-Egress Local Execution**: Runs completely offline inside ephemeral CI runners or developer laptops.
- **Agent-Ready MCP Interface**: Exposes `memento-ci-mcp` (`protocolVersion: 2026-07-28`) for automated failure triage.

## When Competitors Are Strictly Superior

- Choose **`pytest-testmon`** when you want **incremental Python test selection** based on dynamic line coverage.
- Choose **Bazel** or **Pants** when orchestrating **large polyglot or Python monorepos** with hermetic caching.
- Choose **Turborepo** for **JavaScript/TypeScript monorepo** task caching.
- Choose **Launchable** when you want **ML-driven Predictive Test Selection** across massive enterprise CI suites.
- Choose **OpenTelemetry / Jaeger** for **production multi-host distributed tracing**.

## Evaluation Methodology

Each tool was evaluated on documented upstream capabilities: causal log slicing, doc-testing, pre-mortem auditing, boundary input synthesis, test selection, and operational footprint. No synthetic latency benchmarks against external hosted platforms are claimed.

## Deep-Dive Trade-Offs: Local Diagnostics vs. Distributed Pipelines

1. **Zero-Setup CI Triage vs. Full Observability Stacks**: `memento-ci` trims noisy single-job logs immediately with zero collector infrastructure.
2. **Deterministic Boundary Inputs vs. Coverage-Guided Fuzzing**: `lupus.py` exercises obvious edge cases fast; use Atheris/AFL++ for deep security fuzzing.

## Maintenance & Update Cadence

- **Quarterly**: Re-verify upstream links and features for `pytest-testmon`, Bazel, Pants, Turborepo, Launchable, and OpenTelemetry.
- **Per Release**: Re-run `pytest -q --repos memento-ci` alongside `pytest -q`.

## Frequently Asked Questions (FAQ)

**Q: Does `memento-ci` replace OpenTelemetry?**
No. Use OpenTelemetry for multi-host production tracing; use `memento-ci` for single-runner CI log slicing and contract verification.

**Q: Does `memento-ci` perform coverage-guided binary fuzzing?**
No. `lupus.py` synthesizes deterministic boundary inputs for Python callables without instrumentation overhead.

## Summary Recommendation

- **CI Log Slicing, Doc-Testing, Pre-Mortem & Boundary Inputs**: Adopt `memento-ci` (`pip install -e .`).
- **Incremental / Predictive Test Selection**: Pair with **`pytest-testmon`**, **Bazel**, **Pants**, **Turborepo**, or **Launchable**.

## Glossary

- **PTS (Predictive Test Selection)**: Using ML on historical commits/outcomes to run only likely-to-fail tests.
- **TIA (Test Impact Analysis)**: Mapping code changes to affected tests via dependency graphs or coverage.
- **Causal Slice**: Minimal log window immediately preceding an error event.

## Sources & References

1. *Revisiting ML-Based Test Case Prioritization for CI* (arXiv): https://arxiv.org/abs/2311.13413
2. `pytest-testmon` — Test Impact Analysis for pytest: https://testmon.org/
3. Bazel Build & Test System: https://bazel.build/
4. Pants Build System: https://www.pantsbuild.org/
5. Turborepo: https://turborepo.dev/
6. Launchable Predictive Test Selection: https://www.launchableinc.com/
7. OpenTelemetry: https://opentelemetry.io/
8. Model Context Protocol (MCP) Specification: https://modelcontextprotocol.io/specification/

*Maintained in `skupriienko/memento-ci` under Apache-2.0 + Community Seed.*

## Additional Notes

- **Single-Runner Focus**: Designed for fast, local CI job triage without deploying distributed collectors.
- **Zero-Egress Posture**: Event logs, Markdown docs, and CI configs stay strictly local.
- **Complementary Ecosystem**: Pair with `pytest-testmon`, Bazel, Pants, or Launchable for selective test execution.

*Last verified against upstream documentation in 2026.*
