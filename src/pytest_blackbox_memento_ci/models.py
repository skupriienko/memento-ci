"""Typed data models for pytest-blackbox-memento-ci."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True, slots=True)
class FlightEvent:
    """Single structured execution frame captured by FlightRecorder."""

    seq: int
    phase: str
    component: str
    message: str
    is_error: bool = False
    state: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "seq": self.seq,
            "phase": self.phase,
            "component": self.component,
            "message": self.message,
            "is_error": self.is_error,
            "state": dict(self.state),
        }


@dataclass(frozen=True, slots=True)
class CausalSliceResult:
    """Result of slicing a flight-recorder log to its minimal causal window."""

    total_events: int
    kept_events: int
    dropped_noise: int
    failure_seq: int | None
    failure_component: str | None
    events: list[FlightEvent]

    def to_dict(self) -> dict[str, Any]:
        return {
            "total_events": self.total_events,
            "kept_events": self.kept_events,
            "dropped_noise": self.dropped_noise,
            "failure_seq": self.failure_seq,
            "failure_component": self.failure_component,
            "events": [e.to_dict() for e in self.events],
        }


@dataclass(frozen=True, slots=True)
class DocBlock:
    """Fenced code block extracted from Markdown."""

    language: str
    start_line: int
    content: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "language": self.language,
            "start_line": self.start_line,
            "content": self.content,
        }


@dataclass(frozen=True, slots=True)
class DocFinding:
    """Contract violation or syntax error found in a Markdown code block."""

    line: int
    language: str
    severity: str
    rule_id: str
    message: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "line": self.line,
            "language": self.language,
            "severity": self.severity,
            "rule_id": self.rule_id,
            "message": self.message,
        }


@dataclass(frozen=True, slots=True)
class DocContractReport:
    """Verification report for fenced Markdown code and CLI contracts."""

    valid: bool
    blocks_checked: int
    findings: list[DocFinding]

    def to_dict(self) -> dict[str, Any]:
        return {
            "valid": self.valid,
            "blocks_checked": self.blocks_checked,
            "findings": [f.to_dict() for f in self.findings],
        }


@dataclass(frozen=True, slots=True)
class FailureMode:
    """Stoic pre-mortem failure mode definition."""

    mode_id: str
    category: str
    question: str
    mitigation_key: str
    severity: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "mode_id": self.mode_id,
            "category": self.category,
            "question": self.question,
            "mitigation_key": self.mitigation_key,
            "severity": self.severity,
        }


@dataclass(frozen=True, slots=True)
class PremortemFinding:
    """Unmitigated failure mode identified during pre-mortem CI audit."""

    mode_id: str
    category: str
    severity: str
    question: str
    mitigation_key: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "mode_id": self.mode_id,
            "category": self.category,
            "severity": self.severity,
            "question": self.question,
            "mitigation_key": self.mitigation_key,
        }


@dataclass(frozen=True, slots=True)
class PremortemReport:
    """Summary of stoic pre-mortem CI resilience audit."""

    resilience_score: int
    passed: bool
    total_modes: int
    mitigated_count: int
    unmitigated: list[PremortemFinding]

    def to_dict(self) -> dict[str, Any]:
        return {
            "resilience_score": self.resilience_score,
            "passed": self.passed,
            "total_modes": self.total_modes,
            "mitigated_count": self.mitigated_count,
            "unmitigated": [u.to_dict() for u in self.unmitigated],
        }


@dataclass(frozen=True, slots=True)
class BoundaryCase:
    """Adversarial boundary test input synthesized by Lupus."""

    label: str
    target_type: str
    value: Any

    def to_dict(self) -> dict[str, Any]:
        return {
            "label": self.label,
            "target_type": self.target_type,
            "value": self.value,
        }


@dataclass(frozen=True, slots=True)
class FuzzOutcome:
    """Outcome of executing a single boundary case against a target."""

    label: str
    status: str
    detail: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "label": self.label,
            "status": self.status,
            "detail": self.detail,
        }


@dataclass(frozen=True, slots=True)
class FuzzReport:
    """Aggregated report from running Lupus boundary cases on a callable."""

    total_cases: int
    passed_count: int
    expected_rejection_count: int
    crash_count: int
    outcomes: list[FuzzOutcome]

    def to_dict(self) -> dict[str, Any]:
        return {
            "total_cases": self.total_cases,
            "passed_count": self.passed_count,
            "expected_rejection_count": self.expected_rejection_count,
            "crash_count": self.crash_count,
            "outcomes": [o.to_dict() for o in self.outcomes],
        }
