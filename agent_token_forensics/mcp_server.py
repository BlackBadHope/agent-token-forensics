"""Zero-dependency, strictly read-only MCP JSON-RPC 2.0 server over stdio."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, TextIO

from agent_token_forensics import __version__
from agent_token_forensics.analyzer import analyze_files, format_markdown

JSONRPC_VERSION = "2.0"
DEFAULT_PROTOCOL_VERSION = "2024-11-05"
SERVER_NAME = "agent-token-forensics"

PARSE_ERROR = -32700
INVALID_REQUEST = -32600
METHOD_NOT_FOUND = -32601
INVALID_PARAMS = -32602

TOOLS: list[dict[str, Any]] = [
    {
        "name": "analyze_transcripts",
        "description": (
            "Strictly read-only analysis of a JSONL transcript file or directory. "
            "Detects prompt-cache bust events, compaction inflection points, retry loops, "
            "top tools by attributed tokens, and estimated USD cost/savings. "
            "Performs zero writes and zero network calls."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "Path to a JSONL transcript file or directory of JSONL files.",
                },
                "compact_threshold": {
                    "type": "integer",
                    "description": "Context token threshold for compaction inflection detection.",
                    "default": 80_000,
                    "minimum": 1,
                },
                "post_compact_target": {
                    "type": "integer",
                    "description": "Target context tokens after compaction for savings estimation.",
                    "default": 20_000,
                    "minimum": 0,
                },
                "output_format": {
                    "type": "string",
                    "description": "Output format: 'json' for structured payload or 'markdown' for summary table.",
                    "enum": ["json", "markdown"],
                    "default": "json",
                },
            },
            "required": ["path"],
            "additionalProperties": False,
        },
        "annotations": {
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
            "openWorldHint": False,
        },
    },
    {
        "name": "forensics_about",
        "description": (
            "Return server version, supported multi-vendor JSONL transcript schemas, "
            "and strict read-only / zero-telemetry / zero-dependency guarantees."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {},
            "additionalProperties": False,
        },
        "annotations": {
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
            "openWorldHint": False,
        },
    },
]

SUPPORTED_TRANSCRIPT_SCHEMAS: list[dict[str, Any]] = [
    {
        "vendor": "Claude Code / Anthropic",
        "fields": [
            "usage.input_tokens",
            "usage.output_tokens",
            "usage.cache_read_input_tokens",
            "usage.cache_creation_input_tokens",
        ],
    },
    {
        "vendor": "OpenAI / Codex / Cursor",
        "fields": [
            "usage.prompt_tokens",
            "usage.completion_tokens",
            "usage.prompt_tokens_details.cached_tokens",
        ],
    },
    {
        "vendor": "Gemini",
        "fields": [
            "usageMetadata.promptTokenCount",
            "usageMetadata.candidatesTokenCount",
            "usageMetadata.cachedContentTokenCount",
        ],
    },
    {
        "vendor": "Antigravity",
        "fields": [
            "input_tokens",
            "output_tokens",
            "cache_read_tokens",
            "step_update.usage",
        ],
    },
]


def _success_response(req_id: Any, result: dict[str, Any]) -> dict[str, Any]:
    return {"jsonrpc": JSONRPC_VERSION, "id": req_id, "result": result}


def _error_response(req_id: Any, code: int, message: str) -> dict[str, Any]:
    return {"jsonrpc": JSONRPC_VERSION, "id": req_id, "error": {"code": code, "message": message}}


def _tool_result(text: str, *, is_error: bool = False) -> dict[str, Any]:
    return {"content": [{"type": "text", "text": text}], "isError": is_error}


def _validate_int_arg(arguments: dict[str, Any], key: str, default: int, *, minimum: int) -> int:
    value = arguments.get(key)
    if value is None:
        return default
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"'{key}' must be an integer")
    if value < minimum:
        raise ValueError(f"'{key}' must be >= {minimum}")
    return value


def _call_analyze_transcripts(arguments: dict[str, Any]) -> dict[str, Any]:
    raw_path = arguments.get("path")
    if not isinstance(raw_path, str) or not raw_path.strip():
        return _tool_result(
            json.dumps({"error": "'path' must be a non-empty string"}, ensure_ascii=False),
            is_error=True,
        )

    try:
        compact_threshold = _validate_int_arg(arguments, "compact_threshold", 80_000, minimum=1)
        post_compact_target = _validate_int_arg(arguments, "post_compact_target", 20_000, minimum=0)
    except ValueError as exc:
        return _tool_result(json.dumps({"error": str(exc)}, ensure_ascii=False), is_error=True)

    output_format = arguments.get("output_format", "json")
    if output_format is None:
        output_format = "json"
    if not isinstance(output_format, str) or output_format not in {"json", "markdown"}:
        return _tool_result(
            json.dumps({"error": "'output_format' must be 'json' or 'markdown'"}, ensure_ascii=False),
            is_error=True,
        )

    target = Path(raw_path).expanduser().absolute()
    if not target.exists():
        return _tool_result(
            json.dumps({"error": f"path does not exist: {raw_path}"}, ensure_ascii=False),
            is_error=True,
        )

    try:
        report = analyze_files(
            [str(target)],
            compact_threshold=compact_threshold,
            post_compact_target=post_compact_target,
        )
    except (FileNotFoundError, OSError, ValueError) as exc:
        return _tool_result(json.dumps({"error": str(exc)}, ensure_ascii=False), is_error=True)

    if output_format == "markdown":
        return _tool_result(format_markdown(report))

    payload: dict[str, Any] = {
        **report,
        "compaction_inflection_points": report["compaction_recommendations"],
        "cost_summary": {
            "estimated_cost_usd": report["estimated_cost_usd"],
            "estimated_compaction_savings_pct": report["estimated_compaction_savings_pct"],
            "estimated_compaction_savings_usd": report["estimated_compaction_savings_usd"],
            "total_context_tokens": report["total_context_tokens"],
            "cache_hit_ratio": report["cache_hit_ratio"],
        },
        "read_only": True,
    }
    return _tool_result(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True))


def _call_forensics_about() -> dict[str, Any]:
    about = {
        "name": SERVER_NAME,
        "version": __version__,
        "license": "MIT",
        "repository": "https://github.com/BlackBadHope/agent-token-forensics",
        "supported_transcript_schemas": SUPPORTED_TRANSCRIPT_SCHEMAS,
        "guarantees": {
            "read_only": True,
            "zero_telemetry": True,
            "zero_network_calls": True,
            "zero_external_dependencies": True,
            "python_stdlib_only": True,
        },
        "tools": [tool["name"] for tool in TOOLS],
    }
    return _tool_result(json.dumps(about, ensure_ascii=False, indent=2, sort_keys=True))


def handle_request(message: Any) -> dict[str, Any] | None:
    """Process one decoded JSON-RPC 2.0 message and return a response dict or None for notifications."""
    if not isinstance(message, dict):
        return _error_response(None, INVALID_REQUEST, "Request must be a JSON object")

    has_id = "id" in message
    req_id = message.get("id")

    if message.get("jsonrpc") != JSONRPC_VERSION:
        return _error_response(req_id, INVALID_REQUEST, "Invalid or missing jsonrpc version; expected '2.0'")

    method = message.get("method")
    if not isinstance(method, str) or not method:
        return _error_response(req_id, INVALID_REQUEST, "Missing or invalid 'method'")

    params = message.get("params")
    if params is not None and not isinstance(params, dict):
        if not has_id:
            return None
        return _error_response(req_id, INVALID_PARAMS, "'params' must be a JSON object")
    params_dict: dict[str, Any] = params if isinstance(params, dict) else {}

    if method == "notifications/initialized" or not has_id:
        return None

    if method == "initialize":
        client_version = params_dict.get("protocolVersion")
        protocol_version = (
            client_version.strip()
            if isinstance(client_version, str) and client_version.strip()
            else DEFAULT_PROTOCOL_VERSION
        )
        return _success_response(
            req_id,
            {
                "protocolVersion": protocol_version,
                "capabilities": {"tools": {}},
                "serverInfo": {"name": SERVER_NAME, "version": __version__},
            },
        )

    if method == "ping":
        return _success_response(req_id, {})

    if method == "tools/list":
        return _success_response(req_id, {"tools": TOOLS})

    if method == "tools/call":
        tool_name = params_dict.get("name")
        if not isinstance(tool_name, str) or not tool_name:
            return _error_response(req_id, INVALID_PARAMS, "tools/call requires a non-empty string 'name'")
        arguments = params_dict.get("arguments", {})
        if arguments is None:
            arguments = {}
        if not isinstance(arguments, dict):
            return _error_response(req_id, INVALID_PARAMS, "tools/call 'arguments' must be a JSON object")

        if tool_name == "analyze_transcripts":
            return _success_response(req_id, _call_analyze_transcripts(arguments))
        if tool_name == "forensics_about":
            return _success_response(req_id, _call_forensics_about())
        return _error_response(req_id, INVALID_PARAMS, f"Unknown tool: {tool_name}")

    return _error_response(req_id, METHOD_NOT_FOUND, f"Method not found: {method}")


def handle_line(raw_line: str) -> dict[str, Any] | None:
    """Decode and dispatch one newline-delimited JSON-RPC 2.0 line."""
    stripped = raw_line.strip()
    if not stripped:
        return None
    try:
        message = json.loads(stripped)
    except json.JSONDecodeError as exc:
        return _error_response(None, PARSE_ERROR, f"Parse error: {exc.msg}")
    return handle_request(message)


def run_stdio(stdin: TextIO | None = None, stdout: TextIO | None = None) -> int:
    """Run the newline-delimited JSON-RPC 2.0 MCP server loop on stdin/stdout."""
    in_stream = stdin if stdin is not None else sys.stdin
    out_stream = stdout if stdout is not None else sys.stdout
    for raw_line in in_stream:
        response = handle_line(raw_line)
        if response is not None:
            out_stream.write(json.dumps(response, ensure_ascii=False, separators=(",", ":")) + "\n")
            out_stream.flush()
    return 0


def main(argv: list[str] | None = None) -> int:
    """Module entrypoint for `python -m agent_token_forensics.mcp_server`."""
    args = sys.argv[1:] if argv is None else argv
    if args and args[0] in {"-h", "--help"}:
        sys.stderr.write("Usage: python -m agent_token_forensics.mcp_server\n")
        sys.stderr.write("Runs the strictly read-only MCP JSON-RPC 2.0 server over stdio.\n")
        return 0
    return run_stdio()


if __name__ == "__main__":
    raise SystemExit(main())
