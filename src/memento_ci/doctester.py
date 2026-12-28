"""#144 Markdown Doc-Tester: Fenced README/SKILL code and CLI contract verifier."""

from __future__ import annotations

import ast
import json
import re
import shlex
from collections.abc import Sequence

from .models import DocBlock, DocContractReport, DocFinding

_FENCE_OPEN_RE = re.compile(r"^```([a-zA-Z0-9_+-]*)\s*$")
_FENCE_CLOSE_RE = re.compile(r"^```\s*$")


def extract_fenced_blocks(markdown_text: str) -> list[DocBlock]:
    """Extract fenced code blocks with language tag and 1-based start line."""
    blocks: list[DocBlock] = []
    in_block = False
    lang = ""
    start_line = 0
    buf: list[str] = []

    for lineno, line in enumerate(markdown_text.splitlines(), start=1):
        if not in_block:
            match = _FENCE_OPEN_RE.match(line)
            if match:
                in_block = True
                lang = match.group(1).lower()
                start_line = lineno
                buf = []
        else:
            if _FENCE_CLOSE_RE.match(line):
                blocks.append(
                    DocBlock(
                        language=lang,
                        start_line=start_line,
                        content="\n".join(buf),
                    )
                )
                in_block = False
                lang = ""
                buf = []
            else:
                buf.append(line)

    return blocks


def _check_bash_block(
    block: DocBlock,
    cli_name: str | None,
    allowed_commands: set[str],
) -> list[DocFinding]:
    findings: list[DocFinding] = []
    for offset, raw_line in enumerate(block.content.splitlines(), start=1):
        stripped = raw_line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        try:
            tokens = shlex.split(stripped)
        except ValueError as exc:
            findings.append(
                DocFinding(
                    line=block.start_line + offset,
                    language=block.language,
                    severity="error",
                    rule_id="DOC_SHLEX_ERROR",
                    message=f"Unbalanced shell quoting: {exc}",
                )
            )
            continue

        if not tokens:
            continue
        if cli_name and tokens[0] == cli_name and allowed_commands:
            subcmd = next((t for t in tokens[1:] if not t.startswith("-")), None)
            if subcmd is None:
                findings.append(
                    DocFinding(
                        line=block.start_line + offset,
                        language=block.language,
                        severity="warning",
                        rule_id="DOC_CLI_MISSING_SUBCOMMAND",
                        message=f"Invocation of '{cli_name}' has no subcommand",
                    )
                )
            elif subcmd not in allowed_commands:
                findings.append(
                    DocFinding(
                        line=block.start_line + offset,
                        language=block.language,
                        severity="error",
                        rule_id="DOC_CLI_UNKNOWN_SUBCOMMAND",
                        message=(
                            f"Unknown subcommand '{subcmd}' for '{cli_name}' "
                            f"(allowed: {sorted(allowed_commands)})"
                        ),
                    )
                )
    return findings


def _check_python_block(block: DocBlock) -> list[DocFinding]:
    try:
        ast.parse(block.content)
    except SyntaxError as exc:
        return [
            DocFinding(
                line=block.start_line + (exc.lineno or 1),
                language=block.language,
                severity="error",
                rule_id="DOC_PYTHON_SYNTAX",
                message=f"Invalid Python syntax: {exc.msg}",
            )
        ]
    return []


def _check_json_block(block: DocBlock) -> list[DocFinding]:
    try:
        json.loads(block.content)
    except json.JSONDecodeError as exc:
        return [
            DocFinding(
                line=block.start_line + exc.lineno,
                language=block.language,
                severity="error",
                rule_id="DOC_JSON_SYNTAX",
                message=f"Invalid JSON syntax: {exc.msg}",
            )
        ]
    return []


def verify_markdown_contracts(
    markdown_text: str,
    *,
    cli_name: str | None = None,
    allowed_commands: Sequence[str] = (),
) -> DocContractReport:
    """Verify fenced bash, python, and json blocks in a Markdown document."""
    blocks = extract_fenced_blocks(markdown_text)
    allowed_set = {c.strip() for c in allowed_commands if c.strip()}
    findings: list[DocFinding] = []

    for block in blocks:
        if block.language in {"bash", "sh", "zsh"}:
            findings.extend(_check_bash_block(block, cli_name, allowed_set))
        elif block.language in {"python", "py"}:
            findings.extend(_check_python_block(block))
        elif block.language == "json":
            findings.extend(_check_json_block(block))

    return DocContractReport(
        valid=len(findings) == 0,
        blocks_checked=len(blocks),
        findings=findings,
    )
