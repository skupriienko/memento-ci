"""Mutation-sensitivity tests verifying mutants are killed by assertions."""

from __future__ import annotations

import pytest

from pytest_blackbox_memento_ci import (
    FlightRecorder,
    run_premortem_audit,
    slice_causal_window,
    verify_markdown_contracts,
)


def test_mutation_invalid_capacity_raises() -> None:
    with pytest.raises(ValueError, match="capacity"):
        FlightRecorder(capacity=0)
    with pytest.raises(ValueError, match="capacity"):
        FlightRecorder(capacity=-4)


def test_mutation_negative_context_raises() -> None:
    with pytest.raises(ValueError, match="max_context_before"):
        slice_causal_window([], max_context_before=-1)


def test_mutation_premortem_high_severity_blocks_pass() -> None:
    # 7 of 8 mitigated gives 87% (>75%), but missing high-severity key must still fail.
    cfg = {
        "network_timeout_sec": 10,
        "retry_policy": "exp",
        "fail_fast_env_check": True,
        "cache_integrity_check": True,
        "disk_quota_guard": True,
        "job_timeout_minutes": 10,
        "isolated_workspace": False,  # high severity unmitigated
        "rollback_strategy": "revert",
    }
    report = run_premortem_audit(cfg, min_score=75)
    assert report.resilience_score == 88
    assert report.passed is False


def test_mutation_doctester_catches_python_syntax_error() -> None:
    md = "```python\ndef broken(:\n    pass\n```\n"
    report = verify_markdown_contracts(md)
    assert report.valid is False
    assert report.findings[0].rule_id == "DOC_PYTHON_SYNTAX"
