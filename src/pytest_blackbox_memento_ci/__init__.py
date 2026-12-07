"""pytest-blackbox-memento-ci public API."""

from __future__ import annotations

from .blackbox import FlightRecorder, reduce_repro_sequence, slice_causal_window
from .doctester import extract_fenced_blocks, verify_markdown_contracts
from .lupus import SUPPORTED_TYPES, fuzz_callable, synthesize_boundary_inputs
from .memento import FAILURE_MODES, InjectedFailureError, inject_failure_mode, run_premortem_audit
from .models import (
    BoundaryCase,
    CausalSliceResult,
    DocBlock,
    DocContractReport,
    DocFinding,
    FailureMode,
    FlightEvent,
    FuzzOutcome,
    FuzzReport,
    PremortemFinding,
    PremortemReport,
)

__version__ = "0.1.0"

__all__ = [
    "__version__",
    "FAILURE_MODES",
    "SUPPORTED_TYPES",
    "BoundaryCase",
    "CausalSliceResult",
    "DocBlock",
    "DocContractReport",
    "DocFinding",
    "FailureMode",
    "FlightEvent",
    "FlightRecorder",
    "FuzzOutcome",
    "FuzzReport",
    "InjectedFailureError",
    "PremortemFinding",
    "PremortemReport",
    "extract_fenced_blocks",
    "fuzz_callable",
    "inject_failure_mode",
    "reduce_repro_sequence",
    "run_premortem_audit",
    "slice_causal_window",
    "synthesize_boundary_inputs",
    "verify_markdown_contracts",
]
