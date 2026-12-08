"""#168 Pytest-Blackbox: Flight-recorder ring buffer, causal log slicer, and ddmin repro reducer."""

from __future__ import annotations

from collections import deque
from collections.abc import Callable, Sequence
from typing import Any, TypeVar

from .models import CausalSliceResult, FlightEvent

T = TypeVar("T")


class FlightRecorder:
    """Fixed-capacity ring buffer capturing structured execution frames."""

    def __init__(self, capacity: int = 256) -> None:
        if capacity <= 0:
            raise ValueError("capacity must be positive")
        self._capacity = capacity
        self._buffer: deque[FlightEvent] = deque(maxlen=capacity)
        self._seq = 0

    @property
    def capacity(self) -> int:
        return self._capacity

    def record(
        self,
        phase: str,
        component: str,
        message: str,
        *,
        is_error: bool = False,
        state: dict[str, Any] | None = None,
    ) -> FlightEvent:
        """Append a new frame to the ring buffer and return it."""
        self._seq += 1
        event = FlightEvent(
            seq=self._seq,
            phase=phase,
            component=component,
            message=message,
            is_error=is_error,
            state=dict(state) if state else {},
        )
        self._buffer.append(event)
        return event

    def snapshot(self) -> list[FlightEvent]:
        """Return buffered events in chronological order."""
        return list(self._buffer)

    def clear(self) -> None:
        """Clear all buffered frames without resetting sequence monotonicity."""
        self._buffer.clear()


def _parse_event(raw: FlightEvent | dict[str, Any], default_seq: int) -> FlightEvent:
    if isinstance(raw, FlightEvent):
        return raw
    seq_val = raw.get("seq", default_seq)
    seq = int(seq_val) if isinstance(seq_val, (int, float, str)) else default_seq
    state_raw = raw.get("state")
    state = dict(state_raw) if isinstance(state_raw, dict) else {}
    return FlightEvent(
        seq=seq,
        phase=str(raw.get("phase", "unknown")),
        component=str(raw.get("component", "unknown")),
        message=str(raw.get("message", "")),
        is_error=bool(raw.get("is_error", False)),
        state=state,
    )


def slice_causal_window(
    events: Sequence[FlightEvent | dict[str, Any]],
    *,
    max_context_before: int = 5,
) -> CausalSliceResult:
    """Slice a flight-recorder trace to the minimal causal window leading to failure.

    Rules:
    - Locate the first error event (or final event if none is marked is_error).
    - Drop events after the failure event.
    - Deduplicate consecutive identical heartbeat/no-state-change events.
    - Retain events from the failing component, events with state changes,
      and up to `max_context_before` immediately preceding events.
    """
    if max_context_before < 0:
        raise ValueError("max_context_before must be >= 0")

    parsed = [_parse_event(item, idx + 1) for idx, item in enumerate(events)]
    total = len(parsed)
    if total == 0:
        return CausalSliceResult(
            total_events=0,
            kept_events=0,
            dropped_noise=0,
            failure_seq=None,
            failure_component=None,
            events=[],
        )

    failure_idx = next((i for i, ev in enumerate(parsed) if ev.is_error), None)
    if failure_idx is None:
        return CausalSliceResult(
            total_events=total,
            kept_events=0,
            dropped_noise=total,
            failure_seq=None,
            failure_component=None,
            events=[],
        )

    failure_ev = parsed[failure_idx]
    prefix = parsed[: failure_idx + 1]

    # Deduplicate consecutive identical non-error frames with identical state.
    deduped: list[FlightEvent] = []
    for ev in prefix:
        if (
            deduped
            and not ev.is_error
            and ev.phase == deduped[-1].phase
            and ev.component == deduped[-1].component
            and ev.message == deduped[-1].message
            and ev.state == deduped[-1].state
        ):
            continue
        deduped.append(ev)

    tail_start = max(0, len(deduped) - 1 - max_context_before)
    last_state: dict[str, dict[str, Any]] = {}
    kept: list[FlightEvent] = []
    for idx, ev in enumerate(deduped):
        prev_state = last_state.get(ev.component)
        state_changed = bool(ev.state) and ev.state != prev_state
        if ev.state:
            last_state[ev.component] = ev.state

        if (
            ev.is_error
            or ev.component == failure_ev.component
            or state_changed
            or idx >= tail_start
        ):
            kept.append(ev)

    return CausalSliceResult(
        total_events=total,
        kept_events=len(kept),
        dropped_noise=total - len(kept),
        failure_seq=failure_ev.seq,
        failure_component=failure_ev.component,
        events=kept,
    )


def reduce_repro_sequence(
    items: Sequence[T],
    fails: Callable[[list[T]], bool],
) -> list[T]:
    """Reduce a failing sequence to a 1-minimal failing subsequence via ddmin."""
    current = list(items)
    if not current or not fails(current):
        return []

    n = 2
    while len(current) >= 2:
        chunk_size = max(1, len(current) // n)
        reduced = False
        for start in range(0, len(current), chunk_size):
            end = min(len(current), start + chunk_size)
            candidate = current[:start] + current[end:]
            if candidate and fails(candidate):
                current = candidate
                n = max(2, n - 1)
                reduced = True
                break
        if not reduced:
            if n >= len(current):
                break
            n = min(len(current), n * 2)

    return current
