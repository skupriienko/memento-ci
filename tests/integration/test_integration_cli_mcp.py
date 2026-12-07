"""Integration tests for CLI and MCP 2026-07-28 stdio server."""

from __future__ import annotations

import io
import json
from pathlib import Path

from pytest_blackbox_memento_ci.cli import main as cli_main
from pytest_blackbox_memento_ci.mcp_server import (
    MCP_PROTOCOL_VERSION,
    TOOLS,
    serve_stdio,
)


def test_integration_cli_selftest_and_version(capsys: object) -> None:
    assert cli_main(["version", "--json"]) == 0
    assert cli_main(["selftest", "--json"]) == 0


def test_integration_cli_file_workflows(tmp_path: Path) -> None:
    events_path = tmp_path / "events.json"
    events_path.write_text(
        json.dumps(
            [
                {"seq": 1, "phase": "init", "component": "db", "message": "ok"},
                {"seq": 2, "phase": "run", "component": "api", "message": "fail", "is_error": True},
            ]
        ),
        encoding="utf-8",
    )
    assert cli_main(["slice-log", str(events_path), "--json"]) == 0

    cfg_path = tmp_path / "ci.json"
    cfg_path.write_text(
        json.dumps(
            {
                "network_timeout_sec": 15,
                "retry_policy": "exp",
                "fail_fast_env_check": True,
                "cache_integrity_check": True,
                "disk_quota_guard": True,
                "job_timeout_minutes": 10,
                "isolated_workspace": True,
                "rollback_strategy": "revert",
            }
        ),
        encoding="utf-8",
    )
    assert cli_main(["premortem", str(cfg_path), "--json"]) == 0

    md_path = tmp_path / "README.md"
    md_path.write_text(
        "```bash\npytest-blackbox-memento-ci selftest --json\n```\n",
        encoding="utf-8",
    )
    assert (
        cli_main(
            [
                "verify-docs",
                str(md_path),
                "--cli-name",
                "pytest-blackbox-memento-ci",
                "--commands",
                "selftest,version",
                "--json",
            ]
        )
        == 0
    )

    assert cli_main(["synthesize-inputs", "float", "--json"]) == 0


def test_integration_mcp_stdio_roundtrip() -> None:
    assert len(TOOLS) >= 4
    requests = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
        {
            "jsonrpc": "2.0",
            "id": 3,
            "method": "tools/call",
            "params": {
                "name": "blackbox_reduce_repro",
                "arguments": {
                    "items": ["a", "x", "b", "y", "c"],
                    "required_tokens": ["x", "y"],
                },
            },
        },
        {
            "jsonrpc": "2.0",
            "id": 4,
            "method": "tools/call",
            "params": {
                "name": "lupus_synthesize_inputs",
                "arguments": {"target_type": "float", "seed": 1},
            },
        },
    ]
    stdin_buf = io.StringIO("\n".join(json.dumps(r) for r in requests) + "\n")
    stdout_buf = io.StringIO()
    rc = serve_stdio(stdin=stdin_buf, stdout=stdout_buf)
    assert rc == 0

    lines = [json.loads(line) for line in stdout_buf.getvalue().splitlines() if line.strip()]
    assert len(lines) == 4
    assert lines[0]["result"]["protocolVersion"] == MCP_PROTOCOL_VERSION
    assert len(lines[1]["result"]["tools"]) == 5
    reduced_payload = json.loads(lines[2]["result"]["content"][0]["text"])
    assert reduced_payload["reduced"] == ["x", "y"]
    lupus_payload = json.loads(lines[3]["result"]["content"][0]["text"])
    assert lupus_payload["target_type"] == "float"
