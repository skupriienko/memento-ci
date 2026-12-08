"""#189 Lupus: Adversarial boundary input synthesizer and target fuzzer."""

from __future__ import annotations

import math
import random
from collections.abc import Callable
from typing import Any

from .models import BoundaryCase, FuzzOutcome, FuzzReport

SUPPORTED_TYPES = frozenset({"int", "float", "str", "bool", "list", "dict", "path", "json"})


def synthesize_boundary_inputs(
    target_type: str,
    *,
    min_val: int | None = None,
    max_val: int | None = None,
    seed: int = 0,
) -> list[BoundaryCase]:
    """Deterministically synthesize adversarial boundary inputs for a given type."""
    norm = target_type.strip().lower()
    if norm not in SUPPORTED_TYPES:
        raise ValueError(
            f"Unsupported target_type '{target_type}'. "
            f"Expected one of: {sorted(SUPPORTED_TYPES)}"
        )

    rng = random.Random(seed)
    lo = 0 if min_val is None else min_val
    hi = 100 if max_val is None else max_val

    if norm == "int":
        return [
            BoundaryCase("zero", "int", 0),
            BoundaryCase("negative_one", "int", -1),
            BoundaryCase("below_min", "int", lo - 1),
            BoundaryCase("exact_min", "int", lo),
            BoundaryCase("exact_max", "int", hi),
            BoundaryCase("above_max", "int", hi + 1),
            BoundaryCase("int64_max", "int", (1 << 63) - 1),
            BoundaryCase("int64_min", "int", -(1 << 63)),
            BoundaryCase("seeded_random", "int", rng.randint(min(lo, hi), max(lo, hi))),
        ]

    if norm == "float":
        return [
            BoundaryCase("zero", "float", 0.0),
            BoundaryCase("negative_zero", "float", -0.0),
            BoundaryCase("epsilon", "float", 1e-12),
            BoundaryCase("below_min", "float", float(lo) - 0.0001),
            BoundaryCase("above_max", "float", float(hi) + 0.0001),
            BoundaryCase("pos_inf", "float", math.inf),
            BoundaryCase("neg_inf", "float", -math.inf),
            BoundaryCase("nan", "float", math.nan),
        ]

    if norm == "str":
        return [
            BoundaryCase("empty", "str", ""),
            BoundaryCase("whitespace_only", "str", "   \t\n  "),
            BoundaryCase("null_byte", "str", "abc\x00def"),
            BoundaryCase("unicode_rtl_emoji", "str", "\u202ealert\U0001f43a"),
            BoundaryCase("quotes_and_escapes", "str", "'\"\\;`$()"),
            BoundaryCase("oversized_4k", "str", "A" * 4096),
            BoundaryCase("seeded_token", "str", f"tok_{rng.randint(1000, 9999)}"),
        ]

    if norm == "bool":
        return [
            BoundaryCase("true", "bool", True),
            BoundaryCase("false", "bool", False),
            BoundaryCase("int_one", "bool", 1),
            BoundaryCase("int_zero", "bool", 0),
            BoundaryCase("none", "bool", None),
        ]

    if norm == "list":
        return [
            BoundaryCase("empty_list", "list", []),
            BoundaryCase("single_none", "list", [None]),
            BoundaryCase("duplicates", "list", [1, 1, 1, 1]),
            BoundaryCase("mixed_types", "list", [1, "two", None, {"k": 3}]),
            BoundaryCase("large_list", "list", list(range(500))),
        ]

    if norm == "dict":
        return [
            BoundaryCase("empty_dict", "dict", {}),
            BoundaryCase("empty_key", "dict", {"": "val"}),
            BoundaryCase("nested_depth_10", "dict", _nested_dict(10)),
            BoundaryCase("null_values", "dict", {"a": None, "b": None}),
        ]

    if norm == "path":
        return [
            BoundaryCase("empty_path", "path", ""),
            BoundaryCase("dot_dot_traversal", "path", "../../etc/passwd"),
            BoundaryCase("null_byte_path", "path", "file.txt\x00.png"),
            BoundaryCase("trailing_slash", "path", "dir/sub/"),
            BoundaryCase("long_segment", "path", "x" * 255),
        ]

    # norm == "json"
    return [
        BoundaryCase("empty_string", "json", ""),
        BoundaryCase("truncated_object", "json", '{"a": 1'),
        BoundaryCase("empty_object", "json", "{}"),
        BoundaryCase("empty_array", "json", "[]"),
        BoundaryCase("deep_array", "json", ("[" * 64) + ("]" * 64)),
        BoundaryCase("duplicate_keys", "json", '{"k": 1, "k": 2}'),
    ]


def _nested_dict(depth: int) -> dict[str, Any]:
    curr: dict[str, Any] = {"leaf": True}
    for i in range(depth):
        curr = {f"level_{i}": curr}
    return curr


def fuzz_callable(
    target: Callable[[Any], Any],
    cases: list[BoundaryCase],
    *,
    expected_exceptions: tuple[type[BaseException], ...] = (ValueError, TypeError),
) -> FuzzReport:
    """Execute synthesized boundary cases against `target` and classify outcomes."""
    passed = 0
    rejected = 0
    crashed = 0
    outcomes: list[FuzzOutcome] = []

    for case in cases:
        try:
            target(case.value)
            passed += 1
            outcomes.append(FuzzOutcome(case.label, "passed", "ok"))
        except expected_exceptions as exc:
            rejected += 1
            outcomes.append(
                FuzzOutcome(case.label, "expected_rejection", f"{type(exc).__name__}: {exc}")
            )
        except Exception as exc:  # noqa: BLE001
            crashed += 1
            outcomes.append(
                FuzzOutcome(case.label, "unhandled_crash", f"{type(exc).__name__}: {exc}")
            )

    return FuzzReport(
        total_cases=len(cases),
        passed_count=passed,
        expected_rejection_count=rejected,
        crash_count=crashed,
        outcomes=outcomes,
    )
