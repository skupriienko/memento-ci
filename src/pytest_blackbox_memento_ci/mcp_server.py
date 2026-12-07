"""MCP 2026-07-28 stdio JSON-RPC 2.0 server for pytest-blackbox-memento-ci."""

from __future__ import annotations

import json
import math
import sys
from typing import Any, TextIO

from . import __version__
from .blackbox import reduce_repro_sequence, slice_causal_window
from .doctester import verify_markdown_contracts
from .lupus import SUPPORTED_TYPES, synthesize_boundary_inputs
from .memento import run_premortem_audit

MCP_PROTOCOL_VERSION = "2026-07-28"
SERVER_NAME = "pytest-blackbox-memento-ci-mcp"
SERVER_VERSION = __version__
MAX_PAYLOAD_BYTES = 4 * 1024 * 1024  # 4 MiB payload guard

TOOLS: list[dict[str, Any]] = [
    {
        "name": "blackbox_slice_causal_log",
        "description": (
            "Slice a flight-recorder event array to the minimal causal window leading to failure."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "events": {"type": "array", "items": {"type": "object"}},
                "max_context_before": {"type": "integer", "minimum": 0},
            },
            "required": ["events"],
        },
    },
    {
        "name": "blackbox_reduce_repro",
        "description": (
            "Reduce a step sequence to a 1-minimal failing subsequence containing required tokens."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "items": {"type": "array", "items": {"type": "string"}},
                "required_tokens": {"type": "array", "items": {"type": "string"}},
            },
            "required": ["items", "required_tokens"],
        },
    },
    {
        "name": "doctester_verify_markdown",
        "description": "Verify fenced bash, python, and json blocks in a Markdown document.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "markdown_text": {"type": "string"},
                "cli_name": {"type": "string"},
                "allowed_commands": {"type": "array", "items": {"type": "string"}},
            },
            "required": ["markdown_text"],
        },
    },
    {
        "name": "memento_premortem_audit",
        "description": "Audit a CI configuration object against stoic pre-mortem failure modes.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "ci_config": {"type": "object"},
                "min_score": {"type": "integer", "minimum": 0, "maximum": 100},
            },
            "required": ["ci_config"],
        },
    },
    {
        "name": "lupus_synthesize_inputs",
        "description": "Synthesize deterministic adversarial boundary inputs for a target type.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "target_type": {"type": "string", "enum": sorted(SUPPORTED_TYPES)},
                "min_val": {"type": "integer"},
                "max_val": {"type": "integer"},
                "seed": {"type": "integer"},
            },
            "required": ["target_type"],
        },
    },
]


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


def _jsonrpc_result(req_id: Any, result: Any) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": req_id, "result": result}


def _jsonrpc_error(req_id: Any, code: int, message: str) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": req_id, "error": {"code": code, "message": message}}


def _tool_text_response(data: dict[str, Any], is_error: bool = False) -> dict[str, Any]:
    safe_data = _json_safe(data)
    return {
        "content": [{"type": "text", "text": json.dumps(safe_data, sort_keys=True)}],
        "isError": is_error,
    }


def _dispatch_tool(name: str, arguments: dict[str, Any]) -> dict[str, Any]:
    if name == "blackbox_slice_causal_log":
        events = arguments.get("events")
        if not isinstance(events, list):
            return _tool_text_response({"error": "'events' array required"}, is_error=True)
        max_ctx = arguments.get("max_context_before", 5)
        if not isinstance(max_ctx, int) or max_ctx < 0:
            return _tool_text_response(
                {"error": "'max_context_before' must be a non-negative integer"},
                is_error=True,
            )
        res = slice_causal_window(events, max_context_before=max_ctx)
        return _tool_text_response(res.to_dict())

    if name == "blackbox_reduce_repro":
        items = arguments.get("items")
        req_tokens = arguments.get("required_tokens")
        if not isinstance(items, list) or not isinstance(req_tokens, list):
            return _tool_text_response(
                {"error": "'items' and 'required_tokens' arrays required"},
                is_error=True,
            )
        token_set = [str(t) for t in req_tokens]
        reduced = reduce_repro_sequence(
            [str(i) for i in items],
            lambda candidate: all(tok in candidate for tok in token_set),
        )
        return _tool_text_response({"reduced": reduced, "length": len(reduced)})

    if name == "doctester_verify_markdown":
        md = arguments.get("markdown_text")
        if not isinstance(md, str):
            return _tool_text_response({"error": "'markdown_text' string required"}, is_error=True)
        cli_name = arguments.get("cli_name")
        allowed = arguments.get("allowed_commands") or []
        if cli_name is not None and not isinstance(cli_name, str):
            return _tool_text_response({"error": "'cli_name' must be string"}, is_error=True)
        if not isinstance(allowed, list):
            return _tool_text_response(
                {"error": "'allowed_commands' must be array"}, is_error=True
            )
        report = verify_markdown_contracts(
            md,
            cli_name=cli_name,
            allowed_commands=[str(c) for c in allowed],
        )
        return _tool_text_response(report.to_dict(), is_error=not report.valid)

    if name == "memento_premortem_audit":
        cfg = arguments.get("ci_config")
        if not isinstance(cfg, dict):
            return _tool_text_response({"error": "'ci_config' object required"}, is_error=True)
        min_score = arguments.get("min_score", 75)
        if not isinstance(min_score, int):
            return _tool_text_response({"error": "'min_score' must be integer"}, is_error=True)
        pm = run_premortem_audit(cfg, min_score=min_score)
        return _tool_text_response(pm.to_dict(), is_error=not pm.passed)

    if name == "lupus_synthesize_inputs":
        t_type = arguments.get("target_type")
        if not isinstance(t_type, str):
            return _tool_text_response({"error": "'target_type' string required"}, is_error=True)
        min_v = arguments.get("min_val")
        max_v = arguments.get("max_val")
        seed = arguments.get("seed", 0)
        if not isinstance(seed, int):
            return _tool_text_response({"error": "'seed' must be integer"}, is_error=True)
        try:
            cases = synthesize_boundary_inputs(
                t_type,
                min_val=min_v if isinstance(min_v, int) else None,
                max_val=max_v if isinstance(max_v, int) else None,
                seed=seed,
            )
        except ValueError as exc:
            return _tool_text_response({"error": str(exc)}, is_error=True)
        return _tool_text_response(
            {"target_type": t_type, "cases": [c.to_dict() for c in cases]}
        )

    raise KeyError(name)


def handle_raw_line(raw_line: str) -> dict[str, Any] | None:
    """Process a single JSON-RPC 2.0 request line with a 4 MiB payload guard."""
    encoded_len = len(raw_line.encode("utf-8"))
    if encoded_len > MAX_PAYLOAD_BYTES:
        return _jsonrpc_error(
            None,
            -32600,
            f"Payload exceeds 4 MiB limit ({encoded_len} bytes > {MAX_PAYLOAD_BYTES})",
        )
    try:
        req = json.loads(raw_line)
    except json.JSONDecodeError as exc:
        return _jsonrpc_error(None, -32700, f"Parse error: {exc}")

    if not isinstance(req, dict) or req.get("jsonrpc") != "2.0":
        return _jsonrpc_error(None, -32600, "Invalid JSON-RPC 2.0 request")

    req_id = req.get("id")
    method = req.get("method")
    params = req.get("params") or {}
    if not isinstance(method, str):
        return _jsonrpc_error(req_id, -32600, "Missing method name")

    if req_id is None and method.startswith("notifications/"):
        return None

    if method == "initialize":
        return _jsonrpc_result(
            req_id,
            {
                "protocolVersion": MCP_PROTOCOL_VERSION,
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
            },
        )

    if method == "ping":
        return _jsonrpc_result(req_id, {})

    if method == "tools/list":
        return _jsonrpc_result(req_id, {"tools": TOOLS})

    if method == "tools/call":
        if not isinstance(params, dict):
            return _jsonrpc_error(req_id, -32602, "params must be an object")
        tool_name = params.get("name")
        arguments = params.get("arguments") or {}
        if not isinstance(tool_name, str) or not isinstance(arguments, dict):
            return _jsonrpc_error(req_id, -32602, "Invalid tool name or arguments")
        try:
            res = _dispatch_tool(tool_name, arguments)
            return _jsonrpc_result(req_id, res)
        except KeyError:
            return _jsonrpc_error(req_id, -32602, f"Unknown tool: {tool_name}")

    return _jsonrpc_error(req_id, -32601, f"Method not found: {method}")


def serve_stdio(stdin: TextIO | None = None, stdout: TextIO | None = None) -> int:
    """Run blocking stdio JSON-RPC 2.0 loop."""
    in_stream = stdin or sys.stdin
    out_stream = stdout or sys.stdout
    for line in in_stream:
        stripped = line.strip()
        if not stripped:
            continue
        response = handle_raw_line(stripped)
        if response is not None:
            out_stream.write(json.dumps(response, separators=(",", ":")) + "\n")
            out_stream.flush()
    return 0


def main() -> int:
    """MCP server entrypoint."""
    return serve_stdio()


if __name__ == "__main__":
    raise SystemExit(main())
