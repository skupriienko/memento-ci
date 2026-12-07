"""CLI entrypoint for pytest-blackbox-memento-ci."""

from __future__ import annotations

import argparse
import json
import math
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from . import __version__
from .blackbox import FlightRecorder, reduce_repro_sequence, slice_causal_window
from .doctester import verify_markdown_contracts
from .lupus import SUPPORTED_TYPES, synthesize_boundary_inputs
from .memento import run_premortem_audit


def _json_safe(obj: Any) -> Any:
    if isinstance(obj, float) and not math.isfinite(obj):
        if math.isnan(obj):
            return "NaN"
        return "Infinity" if obj > 0 else "-Infinity"
    if isinstance(obj, dict):
        return {k: _json_safe(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_json_safe(v) for v in obj]
    return obj


def _emit(payload: dict[str, Any], as_json: bool) -> None:
    if as_json:
        print(json.dumps(_json_safe(payload), indent=2, sort_keys=True))
    else:
        for key, value in payload.items():
            print(f"{key}: {value}")


def _run_selftest() -> dict[str, Any]:
    recorder = FlightRecorder(capacity=16)
    recorder.record("setup", "db", "init", state={"connected": True})
    recorder.record("run", "worker", "heartbeat")
    recorder.record("run", "worker", "heartbeat")
    recorder.record("run", "auth", "token expired", is_error=True)
    sliced = slice_causal_window(recorder.snapshot())
    reduced = reduce_repro_sequence(
        ["a", "bad1", "b", "bad2"],
        lambda s: "bad1" in s and "bad2" in s,
    )
    doc_rep = verify_markdown_contracts("```json\n{\"ok\": true}\n```\n")
    pm_rep = run_premortem_audit(
        {
            "network_timeout_sec": 30,
            "retry_policy": "exponential",
            "fail_fast_env_check": True,
            "cache_integrity_check": True,
            "disk_quota_guard": True,
            "job_timeout_minutes": 15,
            "isolated_workspace": True,
            "rollback_strategy": "revert-tag",
        }
    )
    cases = synthesize_boundary_inputs("int", min_val=0, max_val=10, seed=1)
    ok = (
        sliced.kept_events == 3
        and reduced == ["bad1", "bad2"]
        and doc_rep.valid
        and pm_rep.passed
        and len(cases) >= 5
    )
    return {
        "ok": ok,
        "blackbox_kept": sliced.kept_events,
        "reduced_len": len(reduced),
        "doctester_valid": doc_rep.valid,
        "premortem_score": pm_rep.resilience_score,
        "lupus_cases": len(cases),
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="pytest-blackbox-memento-ci",
        description="CI resilience & testing toolkit: blackbox, doctester, memento, lupus.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_slice = sub.add_parser("slice-log", help="Slice flight-recorder JSON log to causal window.")
    p_slice.add_argument("log_json", type=Path, help="Path to JSON file containing event list.")
    p_slice.add_argument("--max-context", type=int, default=5)
    p_slice.add_argument("--json", action="store_true")

    p_docs = sub.add_parser("verify-docs", help="Verify fenced Markdown code and CLI contracts.")
    p_docs.add_argument("markdown_path", type=Path, help="Path to Markdown file.")
    p_docs.add_argument("--cli-name", type=str, default=None)
    p_docs.add_argument("--commands", type=str, default="", help="Comma-separated CLI subcommands.")
    p_docs.add_argument("--json", action="store_true")

    p_pm = sub.add_parser("premortem", help="Audit CI config JSON against stoic failure modes.")
    p_pm.add_argument("config_json", type=Path, help="Path to CI config JSON object.")
    p_pm.add_argument("--min-score", type=int, default=75)
    p_pm.add_argument("--json", action="store_true")

    p_syn = sub.add_parser("synthesize-inputs", help="Synthesize adversarial boundary inputs.")
    p_syn.add_argument("target_type", choices=sorted(SUPPORTED_TYPES))
    p_syn.add_argument("--min", dest="min_val", type=int, default=None)
    p_syn.add_argument("--max", dest="max_val", type=int, default=None)
    p_syn.add_argument("--seed", type=int, default=0)
    p_syn.add_argument("--json", action="store_true")

    p_self = sub.add_parser("selftest", help="Run internal smoke verification.")
    p_self.add_argument("--json", action="store_true")

    p_ver = sub.add_parser("version", help="Print package version.")
    p_ver.add_argument("--json", action="store_true")

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(list(argv) if argv is not None else None)

    if args.command == "version":
        _emit({"name": "pytest-blackbox-memento-ci", "version": __version__}, args.json)
        return 0

    if args.command == "selftest":
        res = _run_selftest()
        _emit(res, args.json)
        return 0 if res["ok"] else 1

    if args.command == "slice-log":
        raw = json.loads(args.log_json.read_text(encoding="utf-8"))
        if not isinstance(raw, list):
            print("error: log_json must contain a JSON array of events", file=sys.stderr)
            return 2
        result = slice_causal_window(raw, max_context_before=args.max_context)
        _emit(result.to_dict(), args.json)
        return 0

    if args.command == "verify-docs":
        text = args.markdown_path.read_text(encoding="utf-8")
        cmds = [c.strip() for c in args.commands.split(",") if c.strip()]
        report = verify_markdown_contracts(text, cli_name=args.cli_name, allowed_commands=cmds)
        _emit(report.to_dict(), args.json)
        return 0 if report.valid else 1

    if args.command == "premortem":
        cfg = json.loads(args.config_json.read_text(encoding="utf-8"))
        if not isinstance(cfg, dict):
            print("error: config_json must contain a JSON object", file=sys.stderr)
            return 2
        pm_report = run_premortem_audit(cfg, min_score=args.min_score)
        _emit(pm_report.to_dict(), args.json)
        return 0 if pm_report.passed else 1

    if args.command == "synthesize-inputs":
        cases = synthesize_boundary_inputs(
            args.target_type,
            min_val=args.min_val,
            max_val=args.max_val,
            seed=args.seed,
        )
        _emit({"target_type": args.target_type, "cases": [c.to_dict() for c in cases]}, args.json)
        return 0

    return 2


if __name__ == "__main__":
    raise SystemExit(main())
