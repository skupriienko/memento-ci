"""Fuzz tests exercising Lupus fuzzer and MCP/doctester resilience on adversarial inputs."""

from __future__ import annotations

import json
import random

from pytest_blackbox_memento_ci import (
    SUPPORTED_TYPES,
    fuzz_callable,
    synthesize_boundary_inputs,
    verify_markdown_contracts,
)
from pytest_blackbox_memento_ci.mcp_server import MAX_PAYLOAD_BYTES, handle_raw_line


def test_fuzz_lupus_target_classification() -> None:
    def strict_positive_int(val: object) -> int:
        if isinstance(val, bool) or not isinstance(val, int):
            raise TypeError("int required")
        if val <= 0:
            raise ValueError("must be positive")
        return val * 2

    cases = synthesize_boundary_inputs("int", min_val=0, max_val=50, seed=11)
    report = fuzz_callable(strict_positive_int, cases)
    assert report.total_cases == len(cases)
    assert report.crash_count == 0
    assert report.passed_count > 0
    assert report.expected_rejection_count > 0


def test_fuzz_doctester_random_fences_never_crash() -> None:
    rng = random.Random(2026)
    alphabet = "abc0123` \n'\"\\#{}[]():;\t"
    for _ in range(30):
        blob = "".join(rng.choice(alphabet) for _ in range(120))
        report = verify_markdown_contracts(blob, cli_name="tool", allowed_commands=["run"])
        assert isinstance(report.valid, bool)


def test_fuzz_mcp_malformed_and_oversized_payloads() -> None:
    for bad in ["", "{not json", "[]", json.dumps({"jsonrpc": "1.0", "id": 1, "method": "ping"})]:
        resp = handle_raw_line(bad)
        assert resp is not None
        assert "error" in resp

    oversized = "x" * (MAX_PAYLOAD_BYTES + 1)
    resp_big = handle_raw_line(oversized)
    assert resp_big is not None
    assert resp_big["error"]["code"] == -32600

    for t_name in sorted(SUPPORTED_TYPES):
        cases = synthesize_boundary_inputs(t_name, seed=3)
        assert len(cases) >= 4
