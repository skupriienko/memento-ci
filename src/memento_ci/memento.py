"""#242/#254 Memento Mori: Stoic pre-mortem CI failure-mode auditor and fault injector."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any, TypeVar

from .models import FailureMode, PremortemFinding, PremortemReport

T = TypeVar("T")

FAILURE_MODES: tuple[FailureMode, ...] = (
    FailureMode(
        mode_id="MM-NET-01",
        category="network",
        question="What happens if an upstream registry or API times out?",
        mitigation_key="network_timeout_sec",
        severity="high",
    ),
    FailureMode(
        mode_id="MM-RET-02",
        category="resilience",
        question="What happens if a transient failure occurs mid-pipeline?",
        mitigation_key="retry_policy",
        severity="medium",
    ),
    FailureMode(
        mode_id="MM-ENV-03",
        category="secrets",
        question="What happens if a required environment variable or secret is missing?",
        mitigation_key="fail_fast_env_check",
        severity="high",
    ),
    FailureMode(
        mode_id="MM-CACHE-04",
        category="storage",
        question="What happens if the CI dependency cache is corrupted or stale?",
        mitigation_key="cache_integrity_check",
        severity="medium",
    ),
    FailureMode(
        mode_id="MM-DISK-05",
        category="storage",
        question="What happens if disk space is exhausted during artifact packaging?",
        mitigation_key="disk_quota_guard",
        severity="medium",
    ),
    FailureMode(
        mode_id="MM-TIME-06",
        category="execution",
        question="What happens if a test suite hangs indefinitely?",
        mitigation_key="job_timeout_minutes",
        severity="high",
    ),
    FailureMode(
        mode_id="MM-ISO-07",
        category="isolation",
        question="What happens if concurrent jobs mutate shared global state?",
        mitigation_key="isolated_workspace",
        severity="high",
    ),
    FailureMode(
        mode_id="MM-ROLL-08",
        category="recovery",
        question="What happens if deployment fails after partial artifact publication?",
        mitigation_key="rollback_strategy",
        severity="medium",
    ),
)


class InjectedFailureError(RuntimeError):
    """Deterministic failure raised by Memento Mori fault injection."""

    def __init__(self, mode_id: str, detail: str) -> None:
        super().__init__(f"[{mode_id}] {detail}")
        self.mode_id = mode_id
        self.detail = detail


def _is_mitigated(config: dict[str, Any], key: str) -> bool:
    val = config.get(key)
    if val is None or val is False or val == "" or val == 0:
        return False
    return not (isinstance(val, (list, dict)) and len(val) == 0)


def run_premortem_audit(
    ci_config: dict[str, Any],
    *,
    min_score: int = 75,
) -> PremortemReport:
    """Evaluate a CI configuration against stoic pre-mortem failure modes."""
    unmitigated: list[PremortemFinding] = []
    mitigated_count = 0

    for mode in FAILURE_MODES:
        if _is_mitigated(ci_config, mode.mitigation_key):
            mitigated_count += 1
        else:
            unmitigated.append(
                PremortemFinding(
                    mode_id=mode.mode_id,
                    category=mode.category,
                    severity=mode.severity,
                    question=mode.question,
                    mitigation_key=mode.mitigation_key,
                )
            )

    total = len(FAILURE_MODES)
    score = round((mitigated_count / total) * 100) if total else 100
    has_high_risk = any(f.severity == "high" for f in unmitigated)
    passed = score >= min_score and not has_high_risk

    return PremortemReport(
        resilience_score=score,
        passed=passed,
        total_modes=total,
        mitigated_count=mitigated_count,
        unmitigated=unmitigated,
    )


def inject_failure_mode(
    mode_id: str,
    target: Callable[[], T],
    *,
    should_inject: bool = True,
) -> T:
    """Deterministically inject a cataloged failure mode before invoking `target`."""
    known = {m.mode_id: m for m in FAILURE_MODES}
    if mode_id not in known:
        raise ValueError(f"Unknown failure mode: {mode_id}")
    if should_inject:
        mode = known[mode_id]
        raise InjectedFailureError(mode_id, mode.question)
    return target()
