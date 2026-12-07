"""Property-based invariant tests (deterministic, zero external deps)."""

from __future__ import annotations

import random

from pytest_blackbox_memento_ci import (
    SUPPORTED_TYPES,
    reduce_repro_sequence,
    run_premortem_audit,
    slice_causal_window,
    synthesize_boundary_inputs,
)


def test_property_causal_slice_conservation_and_order() -> None:
    rng = random.Random(123)
    for _ in range(25):
        events = []
        for seq in range(1, rng.randint(2, 30)):
            events.append(
                {
                    "seq": seq,
                    "phase": rng.choice(["init", "run", "teardown"]),
                    "component": rng.choice(["db", "api", "auth"]),
                    "message": rng.choice(["tick", "req", "boom"]),
                    "is_error": seq == 10 or rng.random() < 0.15,
                    "state": {"v": rng.randint(0, 2)},
                }
            )
        res = slice_causal_window(events, max_context_before=3)
        assert res.kept_events + res.dropped_noise == res.total_events
        seqs = [e.seq for e in res.events]
        assert seqs == sorted(seqs)


def test_property_ddmin_1_minimality() -> None:
    rng = random.Random(99)
    for _ in range(20):
        n = rng.randint(4, 18)
        items = [f"item_{i}" for i in range(n)]
        a, b = sorted(rng.sample(items, 2))
        reduced = reduce_repro_sequence(items, lambda s, x=a, y=b: x in s and y in s)
        assert a in reduced and b in reduced
        for idx in range(len(reduced)):
            without = reduced[:idx] + reduced[idx + 1 :]
            assert not (a in without and b in without)


def test_property_premortem_monotonicity() -> None:
    keys = [
        "network_timeout_sec",
        "retry_policy",
        "fail_fast_env_check",
        "cache_integrity_check",
        "disk_quota_guard",
        "job_timeout_minutes",
        "isolated_workspace",
        "rollback_strategy",
    ]
    cfg: dict[str, object] = {}
    prev_score = -1
    for key in keys:
        cfg[key] = True
        rep = run_premortem_audit(cfg)
        assert rep.resilience_score >= prev_score
        prev_score = rep.resilience_score
    assert prev_score == 100


def test_property_lupus_determinism_across_all_types() -> None:
    for t_name in sorted(SUPPORTED_TYPES):
        first = synthesize_boundary_inputs(t_name, min_val=-5, max_val=5, seed=42)
        second = synthesize_boundary_inputs(t_name, min_val=-5, max_val=5, seed=42)
        assert [c.label for c in first] == [c.label for c in second]
        assert len(first) >= 4
