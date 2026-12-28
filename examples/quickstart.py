"""Quickstart example for memento-ci: causal log slicing, doc-testing, pre-mortem, and fuzzing."""

from __future__ import annotations

import json

from memento_ci import (
    FlightEvent,
    fuzz_callable,
    run_premortem_audit,
    slice_causal_window,
    synthesize_boundary_inputs,
    verify_markdown_contracts,
)


def divide_budget(n: int) -> float:
    if n == 0:
        raise ValueError("divisor cannot be zero")
    return 100.0 / n


def main() -> None:
    events = [
        FlightEvent(seq=1, phase="init", component="boot", message="started", is_error=False),
        FlightEvent(
            seq=2, phase="fetch", component="http", message="slow upstream", is_error=False
        ),  # noqa: E501
        FlightEvent(
            seq=3, phase="parse", component="json", message="unexpected EOF", is_error=True
        ),  # noqa: E501
    ]
    sliced = slice_causal_window(events, max_context_before=2)
    doc_report = verify_markdown_contracts(
        "# Demo\n```bash\nmemento-ci selftest\n```\n",
        cli_name="memento-ci",
        allowed_commands=["selftest", "version"],
    )
    premortem = run_premortem_audit({"timeout_seconds": 300, "retries": 2, "lockfile": True})
    cases = synthesize_boundary_inputs("int", min_val=-5, max_val=5, seed=7)
    fuzz = fuzz_callable(divide_budget, cases, expected_exceptions=(ValueError, TypeError))

    assert len(sliced.events) >= 2  # noqa: S101
    assert doc_report.valid  # noqa: S101
    assert premortem.resilience_score >= 0  # noqa: S101
    assert fuzz.total_cases == len(cases)  # noqa: S101

    print(
        json.dumps(
            {
                "sliced_events": len(sliced.events),
                "doc_valid": doc_report.valid,
                "resilience_score": premortem.resilience_score,
                "fuzz_cases": fuzz.total_cases,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
