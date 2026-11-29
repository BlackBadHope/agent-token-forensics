"""CLI for `agent-token-forensics`."""

from __future__ import annotations

import argparse
import json
import sys

from agent_token_forensics.analyzer import analyze_files, format_markdown, format_text


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="agent-token-forensics",
        description="Read-only JSONL token & prompt-cache burn forensics for AI coding agents.",
    )
    sub = parser.add_subparsers(dest="cmd", required=True)
    pa = sub.add_parser("analyze", help="Analyze one or more JSONL transcript files or directories.")
    pa.add_argument("paths", nargs="+", help="JSONL file(s) or directory path(s) to scan read-only.")
    pa.add_argument("--compact-threshold", type=int, default=80_000)
    pa.add_argument("--post-compact-target", type=int, default=20_000)
    pa.add_argument("--loop-threshold", type=int, default=3)
    pa.add_argument("--json", action="store_true", help="Emit JSON output.")
    pa.add_argument("--markdown", action="store_true", help="Emit Markdown summary table.")
    sub.add_parser(
        "mcp-serve",
        help="Run the strictly read-only MCP JSON-RPC 2.0 server over stdio.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.cmd == "mcp-serve":
        from agent_token_forensics.mcp_server import run_stdio

        return run_stdio()
    try:
        report = analyze_files(
            args.paths,
            compact_threshold=args.compact_threshold,
            post_compact_target=args.post_compact_target,
            loop_threshold=args.loop_threshold,
        )
    except (FileNotFoundError, OSError, ValueError) as exc:
        print(f"agent-token-forensics error: {exc}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True))
    elif args.markdown:
        print(format_markdown(report))
    else:
        print(format_text(report))
    return 0
