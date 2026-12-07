"""Unit tests for all four consolidated BWI modules."""

from __future__ import annotations

import pytest

from pytest_blackbox_memento_ci import (
    FlightRecorder,
    InjectedFailureError,
    inject_failure_mode,
    reduce_repro_sequence,
    run_premortem_audit,
    slice_causal_window,
    synthesize_boundary_inputs,
    verify_markdown_contracts,
)


def test_flight_recorder_ring_buffer_capacity() -> None:
    rec = FlightRecorder(capacity=3)
    for i in range(5):
        rec.record("run", "worker", f"msg-{i}")
    snap = rec.snapshot()
    assert len(snap) == 3
    assert [e.seq for e in snap] == [3, 4, 5]


def test_slice_causal_window_dedup_and_tail() -> None:
    rec = FlightRecorder(capacity=32)
    rec.record("setup", "db", "connect", state={"pool": 1})
    for _ in range(6):
        rec.record("loop", "heartbeat", "ping", state={"ok": True})
    rec.record("exec", "auth", "verify_token", is_error=True)
    rec.record("cleanup", "worker", "post-crash")

    res = slice_causal_window(rec.snapshot(), max_context_before=1)
    assert res.failure_component == "auth"
    assert res.failure_seq == 8
    assert res.kept_events < res.total_events
    assert res.events[-1].is_error is True
    assert all(e.seq <= 8 for e in res.events)


def test_reduce_repro_sequence_ddmin() -> None:
    items = ["step1", "noiseA", "trigger1", "noiseB", "noiseC", "trigger2", "noiseD"]
    reduced = reduce_repro_sequence(
        items,
        lambda seq: "trigger1" in seq and "trigger2" in seq,
    )
    assert reduced == ["trigger1", "trigger2"]


def test_doctester_detects_unknown_cli_and_invalid_json() -> None:
    md = """
```bash
my-cli bogus-cmd --flag
```

```json
{"broken":
```

```python
def ok():
    return 1
```
"""
    report = verify_markdown_contracts(
        md,
        cli_name="my-cli",
        allowed_commands=["run", "check"],
    )
    assert not report.valid
    assert report.blocks_checked == 3
    rules = {f.rule_id for f in report.findings}
    assert "DOC_CLI_UNKNOWN_SUBCOMMAND" in rules
    assert "DOC_JSON_SYNTAX" in rules


def test_memento_premortem_audit_and_injection() -> None:
    weak_report = run_premortem_audit({"retry_policy": "fixed"})
    assert not weak_report.passed
    assert weak_report.resilience_score < 50

    strong_cfg = {
        "network_timeout_sec": 10,
        "retry_policy": "exponential",
        "fail_fast_env_check": True,
        "cache_integrity_check": True,
        "disk_quota_guard": True,
        "job_timeout_minutes": 15,
        "isolated_workspace": True,
        "rollback_strategy": "revert",
    }
    strong_report = run_premortem_audit(strong_cfg)
    assert strong_report.passed
    assert strong_report.resilience_score == 100

    with pytest.raises(InjectedFailureError):
        inject_failure_mode("MM-NET-01", lambda: "ok", should_inject=True)
    assert inject_failure_mode("MM-NET-01", lambda: "ok", should_inject=False) == "ok"


def test_lupus_synthesize_boundary_inputs() -> None:
    cases = synthesize_boundary_inputs("int", min_val=10, max_val=20, seed=5)
    labels = {c.label for c in cases}
    assert {"below_min", "exact_min", "exact_max", "above_max"} <= labels
    values = {c.label: c.value for c in cases}
    assert values["below_min"] == 9
    assert values["above_max"] == 21
