#!/usr/bin/env python3
"""Self-contained read-only JSONL token & prompt-cache burn forensics (Python 3.10+ stdlib only)."""

from __future__ import annotations

import argparse
import json
import os
import sys
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

SKIP_DIRS = frozenset({".git", "__pycache__", "node_modules", ".venv", "venv"})
PRICING_PER_M: dict[str, tuple[float, float, float, float]] = {
    "opus": (15.0, 75.0, 1.5, 18.75),
    "sonnet": (3.0, 15.0, 0.3, 3.75),
    "haiku": (0.8, 4.0, 0.08, 1.0),
    "gpt-4o": (2.5, 10.0, 1.25, 2.5),
    "codex": (2.0, 8.0, 0.5, 2.0),
    "o3": (2.0, 8.0, 0.5, 2.0),
    "gemini": (1.25, 10.0, 0.31, 1.25),
    "default": (3.0, 15.0, 0.3, 3.75),
}


@dataclass(frozen=True)
class Turn:
    source_file: str
    line_number: int
    turn_index: int
    model: str
    input_tokens: int
    output_tokens: int
    cache_read_tokens: int = 0
    cache_write_tokens: int = 0
    tools: tuple[str, ...] = field(default_factory=tuple)

    @property
    def total_context(self) -> int:
        return self.input_tokens + self.cache_read_tokens + self.cache_write_tokens

    @property
    def cache_hit_ratio(self) -> float:
        return (self.cache_read_tokens / self.total_context) if self.total_context > 0 else 0.0


def _as_int(val: Any) -> int:
    return int(val) if not isinstance(val, bool) and isinstance(val, (int, float)) and val > 0 else 0


def _extract_tools(obj: dict[str, Any]) -> tuple[str, ...]:
    names: list[str] = []
    raw_tc = obj.get("tool_calls")
    if isinstance(raw_tc, list):
        for item in raw_tc:
            if isinstance(item, dict):
                name = item.get("name") or (item.get("function") or {}).get("name")
                if isinstance(name, str) and name.strip():
                    names.append(name.strip())
    msg = obj.get("message")
    content = msg.get("content") if isinstance(msg, dict) else obj.get("content")
    if isinstance(content, list):
        for blk in content:
            if isinstance(blk, dict) and blk.get("type") in {"tool_use", "function_call"}:
                name = blk.get("name")
                if isinstance(name, str) and name.strip():
                    names.append(name.strip())
    return tuple(names)


def _extract_model(obj: dict[str, Any], default_model: str = "unknown") -> str:
    for box in (obj, obj.get("message"), obj.get("response"), obj.get("step_update"), obj.get("init")):
        if isinstance(box, dict):
            m = box.get("model") or box.get("modelVersion")
            if isinstance(m, str) and m.strip():
                return m.strip()
    return default_model


def _extract_usage(obj: dict[str, Any]) -> dict[str, Any]:
    for key in ("usage", "usageMetadata"):
        if isinstance(obj.get(key), dict):
            return obj[key]
    for nest in ("message", "response", "payload", "step_update"):
        sub = obj.get(nest)
        if isinstance(sub, dict):
            for key in ("usage", "usageMetadata"):
                if isinstance(sub.get(key), dict):
                    return sub[key]
    return obj


def _parse_tokens(usage: dict[str, Any]) -> tuple[int, int, int, int]:
    in_tok = _as_int(usage.get("input_tokens"))
    out_tok = _as_int(usage.get("output_tokens"))
    cr = _as_int(usage.get("cache_read_input_tokens") or usage.get("cache_read_tokens"))
    cw = _as_int(usage.get("cache_creation_input_tokens") or usage.get("cache_creation_tokens"))
    if in_tok == 0 and out_tok == 0 and ("prompt_tokens" in usage or "completion_tokens" in usage):
        pt = _as_int(usage.get("prompt_tokens"))
        out_tok = _as_int(usage.get("completion_tokens"))
        det = usage.get("prompt_tokens_details")
        if isinstance(det, dict):
            cr = _as_int(det.get("cached_tokens"))
        in_tok = max(0, pt - cr)
    if in_tok == 0 and out_tok == 0 and ("promptTokenCount" in usage or "candidatesTokenCount" in usage):
        pt = _as_int(usage.get("promptTokenCount"))
        out_tok = _as_int(usage.get("candidatesTokenCount"))
        cr = _as_int(usage.get("cachedContentTokenCount"))
        in_tok = max(0, pt - cr)
    return in_tok, out_tok, cr, cw


def parse_file(path: Path, source_label: str | None = None) -> list[Turn]:
    label = source_label if source_label is not None else path.name
    turns: list[Turn] = []
    idx = 0
    session_model = "unknown"
    pending_tools: list[str] = []
    fallback_res: tuple[int, dict[str, Any], tuple[int, int, int, int]] | None = None
    with path.open("r", encoding="utf-8", errors="replace") as fh:
        for lno, raw in enumerate(fh, start=1):
            s = raw.strip()
            if not s or not s.startswith("{"):
                continue
            try:
                obj = json.loads(s)
            except (json.JSONDecodeError, TypeError, ValueError):
                continue
            if not isinstance(obj, dict):
                continue
            ev = str(obj.get("event") or "").lower()
            if ev == "init":
                session_model = _extract_model(obj, session_model)
                continue
            su = obj.get("step_update")
            if isinstance(su, dict) and su.get("step_type") == "tool":
                if su.get("state") in {"DONE", "ERROR"}:
                    tname = su.get("tool_name") or (su.get("tool_info") or {}).get("name")
                    if isinstance(tname, str) and tname.strip():
                        if turns:
                            last = turns[-1]
                            turns[-1] = Turn(
                                last.source_file,
                                last.line_number,
                                last.turn_index,
                                last.model,
                                last.input_tokens,
                                last.output_tokens,
                                last.cache_read_tokens,
                                last.cache_write_tokens,
                                (*last.tools, tname.strip()),
                            )
                        else:
                            pending_tools.append(tname.strip())
                continue
            if ev == "result" and isinstance(obj.get("result"), dict):
                ru = obj["result"].get("usage")
                if isinstance(ru, dict):
                    toks = _parse_tokens(ru)
                    if any(toks):
                        fallback_res = (lno, obj["result"], toks)
                continue
            in_tok, out_tok, cr, cw = _parse_tokens(_extract_usage(obj))
            if in_tok == 0 and out_tok == 0 and cr == 0 and cw == 0:
                continue
            idx += 1
            tools = _extract_tools(obj)
            if pending_tools:
                tools = (*pending_tools, *tools)
                pending_tools.clear()
            turns.append(Turn(label, lno, idx, _extract_model(obj, session_model), in_tok, out_tok, cr, cw, tools))
    if not turns and fallback_res is not None:
        lno, ro, (in_tok, out_tok, cr, cw) = fallback_res
        turns.append(
            Turn(label, lno, 1, _extract_model(ro, session_model), in_tok, out_tok, cr, cw, tuple(pending_tools))
        )
    return turns


def collect_entries(paths: list[str]) -> list[tuple[Path, str]]:
    entries: dict[Path, str] = {}
    for raw in paths:
        target = Path(raw).expanduser().absolute()
        if not target.exists():
            raise FileNotFoundError(f"path does not exist: {target}")
        if target.is_file():
            entries.setdefault(target, target.name)
            continue
        for root, dirs, files in os.walk(target):
            dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
            for fname in sorted(files):
                if fname.lower().endswith(".jsonl"):
                    fpath = Path(root) / fname
                    entries.setdefault(fpath, fpath.relative_to(target).as_posix())
    sorted_items = sorted(entries.items(), key=lambda item: item[0])
    counts: dict[str, int] = {}
    for _p, lbl in sorted_items:
        counts[lbl] = counts.get(lbl, 0) + 1
    if any(c > 1 for c in counts.values()):
        colliding = [p for p, lbl in sorted_items if counts[lbl] > 1]
        try:
            common = Path(os.path.commonpath([str(p.parent) for p in colliding]))
        except ValueError:
            common = None
        out: list[tuple[Path, str]] = []
        for fpath, lbl in sorted_items:
            final_lbl = lbl
            if counts[lbl] > 1:
                if common is not None:
                    try:
                        final_lbl = fpath.relative_to(common).as_posix()
                    except ValueError:
                        final_lbl = fpath.as_posix()
                else:
                    final_lbl = fpath.as_posix()
            out.append((fpath, final_lbl))
        return out
    return sorted_items


def collect_files(paths: list[str]) -> list[Path]:
    return [fpath for fpath, _lbl in collect_entries(paths)]


def turn_cost(t: Turn) -> float:
    low = t.model.lower()
    rates = PRICING_PER_M["default"]
    for k, r in PRICING_PER_M.items():
        if k != "default" and k in low:
            rates = r
            break
    return (
        t.input_tokens * rates[0]
        + t.output_tokens * rates[1]
        + t.cache_read_tokens * rates[2]
        + t.cache_write_tokens * rates[3]
    ) / 1_000_000.0


def analyze(
    turns: list[Turn], *, compact_threshold: int, post_compact_target: int, loop_threshold: int
) -> dict[str, Any]:
    if compact_threshold <= 0:
        raise ValueError("compact_threshold must be positive")
    total_in = sum(t.input_tokens for t in turns)
    total_out = sum(t.output_tokens for t in turns)
    total_cr = sum(t.cache_read_tokens for t in turns)
    total_cw = sum(t.cache_write_tokens for t in turns)
    total_ctx = total_in + total_cr + total_cw
    total_cost = round(sum(turn_cost(t) for t in turns), 4)

    by_file: dict[str, list[Turn]] = defaultdict(list)
    tool_tokens: dict[str, int] = defaultdict(int)
    tool_calls: dict[str, int] = defaultdict(int)
    for t in turns:
        by_file[t.source_file].append(t)
        for tool in t.tools:
            tool_calls[tool] += 1
            tool_tokens[tool] += t.total_context + t.output_tokens

    busts, loops, recs = [], [], []
    saveable_ctx, saveable_usd = 0, 0.0
    for fname, fturns in sorted(by_file.items()):
        prev_warm, first_over = False, None
        run_sig: tuple[str, ...] | None = None
        run_len, run_start = 0, 0
        for pos, t in enumerate(fturns):
            ctx, ratio = t.total_context, t.cache_hit_ratio
            if prev_warm and ctx >= 10_000 and ratio < 0.30:
                busts.append(
                    {
                        "file": fname,
                        "turn": t.turn_index,
                        "context_tokens": ctx,
                        "cache_hit_ratio": round(ratio, 3),
                    }
                )
            prev_warm = ctx >= 10_000 and ratio >= 0.70
            if first_over is None and ctx >= compact_threshold:
                first_over = pos
            if t.tools and t.tools == run_sig:
                run_len += 1
            else:
                if run_sig and run_len >= loop_threshold:
                    loops.append({"file": fname, "start_turn": run_start, "repeats": run_len, "tools": list(run_sig)})
                run_sig, run_len, run_start = (t.tools, 1, t.turn_index) if t.tools else (None, 0, 0)
        if run_sig and run_len >= loop_threshold:
            loops.append({"file": fname, "start_turn": run_start, "repeats": run_len, "tools": list(run_sig)})
        if first_over is not None and fturns[first_over + 1 :]:
            tail = fturns[first_over + 1 :]
            excess = sum(max(0, t.total_context - post_compact_target) for t in tail)
            tctx = sum(t.total_context for t in tail)
            tcost = sum(turn_cost(t) for t in tail)
            usd_saved = round(tcost * (excess / tctx) * 0.85, 4) if tctx > 0 else 0.0
            saveable_ctx += excess
            saveable_usd += usd_saved
            inf = fturns[first_over]
            recs.append(
                {
                    "file": fname,
                    "compact_after_turn": inf.turn_index,
                    "context_at_inflection": inf.total_context,
                    "tail_turns": len(tail),
                    "saveable_context_tokens": excess,
                    "est_savings_usd": usd_saved,
                }
            )

    return {
        "files_analyzed": len(by_file),
        "turns": len(turns),
        "uncached_input_tokens": total_in,
        "output_tokens": total_out,
        "cache_read_tokens": total_cr,
        "cache_write_tokens": total_cw,
        "total_context_tokens": total_ctx,
        "cache_hit_ratio": round(total_cr / total_ctx, 4) if total_ctx > 0 else 0.0,
        "estimated_cost_usd": total_cost,
        "compact_threshold": compact_threshold,
        "estimated_compaction_savings_pct": round((saveable_ctx / total_ctx) * 100.0, 1) if total_ctx > 0 else 0.0,
        "estimated_compaction_savings_usd": round(saveable_usd, 4),
        "cache_bust_events": busts,
        "retry_loops": loops,
        "compaction_recommendations": recs,
        "top_tools_by_tokens": [
            {"tool": name, "calls": tool_calls[name], "attributed_tokens": tok}
            for name, tok in sorted(tool_tokens.items(), key=lambda kv: (-kv[1], kv[0]))[:10]
        ],
    }


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Read-only JSONL token & prompt-cache burn forensics.")
    sub = p.add_subparsers(dest="cmd", required=True)
    pa = sub.add_parser("analyze")
    pa.add_argument("paths", nargs="+")
    pa.add_argument("--compact-threshold", type=int, default=80_000)
    pa.add_argument("--post-compact-target", type=int, default=20_000)
    pa.add_argument("--loop-threshold", type=int, default=3)
    pa.add_argument("--json", action="store_true")
    pa.add_argument("--markdown", action="store_true")
    args = p.parse_args(argv)
    try:
        turns: list[Turn] = []
        for fpath, label in collect_entries(args.paths):
            turns.extend(parse_file(fpath, source_label=label))
        rep = analyze(
            turns,
            compact_threshold=args.compact_threshold,
            post_compact_target=args.post_compact_target,
            loop_threshold=args.loop_threshold,
        )
    except (FileNotFoundError, OSError, ValueError) as exc:
        print(f"token_forensics error: {exc}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(rep, ensure_ascii=False, indent=2, sort_keys=True))
    elif args.markdown:
        print(
            f"# Token Forensics\n\n| Metric | Value |\n|---|---:|\n"
            f"| Turns | {rep['turns']} |\n| Context Tokens | {rep['total_context_tokens']:,} |\n"
            f"| Cache Hit Ratio | {rep['cache_hit_ratio'] * 100:.1f}% |\n"
            f"| Est. Cost | ${rep['estimated_cost_usd']:.4f} |\n"
            f"| Compaction Savings | {rep['estimated_compaction_savings_pct']:.1f}% |\n"
            f"| Cache Busts / Loops | {len(rep['cache_bust_events'])} / {len(rep['retry_loops'])} |"
        )
    else:
        print(
            f"forensics files={rep['files_analyzed']} turns={rep['turns']} "
            f"ctx={rep['total_context_tokens']} hit_ratio={rep['cache_hit_ratio']:.3f} "
            f"est_usd={rep['estimated_cost_usd']:.4f} savings_pct={rep['estimated_compaction_savings_pct']:.1f} "
            f"busts={len(rep['cache_bust_events'])} loops={len(rep['retry_loops'])}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
