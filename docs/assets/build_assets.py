#!/usr/bin/env python3
"""Generate Integrity Technical Monograph SVG assets for agent-token-forensics.

Signature Accent: Amber Instrument (#d29922 Dark / #9a6700 Light).
Zero external fonts, zero remote URLs, strict GitHub CSP safety.
"""

from __future__ import annotations

from html import escape
from pathlib import Path

ASSETS_DIR = Path(__file__).resolve().parent

FONT_SANS = '-apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif'
FONT_MONO = 'ui-monospace, SFMono-Regular, Menlo, Consolas, monospace'

THEMES = {
    "dark": {
        "canvas": "#0d1117",
        "surface": "#161b22",
        "elevated": "#1c2128",
        "border": "#30363d",
        "text_primary": "#f0f6fc",
        "text_secondary": "#9198a1",
        "text_muted": "#6e7681",
        "grid_dot": "#21262d",
        "grid_opacity": "0.45",
        "accent": "#d29922",
        "accent_fill": "rgba(210,153,34,0.13)",
        "accent_border": "rgba(210,153,34,0.40)",
        "pass_text": "#3fb950",
        "pass_fill": "rgba(63,185,80,0.12)",
        "pass_border": "rgba(63,185,80,0.35)",
        "block_text": "#f85149",
        "block_fill": "rgba(248,81,73,0.12)",
        "block_border": "rgba(248,81,73,0.35)",
        "chart_area": "rgba(210,153,34,0.12)",
        "chart_grid": "#21262d",
    },
    "light": {
        "canvas": "#ffffff",
        "surface": "#f6f8fa",
        "elevated": "#ffffff",
        "border": "#d0d7de",
        "text_primary": "#1f2328",
        "text_secondary": "#59636e",
        "text_muted": "#6e7781",
        "grid_dot": "#e6ebf1",
        "grid_opacity": "0.65",
        "accent": "#9a6700",
        "accent_fill": "#fff8c5",
        "accent_border": "#ebd165",
        "pass_text": "#1a7f37",
        "pass_fill": "#dafbe1",
        "pass_border": "#82e596",
        "block_text": "#cf222e",
        "block_fill": "#ffebe9",
        "block_border": "#ffaba8",
        "chart_area": "rgba(154,103,0,0.10)",
        "chart_grid": "#e6ebf1",
    },
}


def dot_grid_defs(pid: str, t: dict[str, str]) -> str:
    return (
        f'<pattern id="{pid}" width="20" height="20" patternUnits="userSpaceOnUse">'
        f'<circle cx="2" cy="2" r="1" fill="{t["grid_dot"]}" opacity="{t["grid_opacity"]}"/>'
        f"</pattern>"
    )


def oscilloscope_mark(x: int, y: int, size: int, t: dict[str, str]) -> str:
    s = size
    return f"""
  <g transform="translate({x},{y})">
    <rect width="{s}" height="{s}" rx="12" fill="{t["accent_fill"]}" stroke="{t["accent_border"]}" stroke-width="1"/>
    <line x1="9" y1="{s * 0.56:.1f}" x2="{s - 9}" y2="{s * 0.56:.1f}" stroke="{t["accent"]}" stroke-width="1" stroke-dasharray="2.5 2.5" opacity="0.45"/>
    <polyline points="9,{s * 0.68:.1f} 16,{s * 0.60:.1f} 22,{s * 0.44:.1f} 28,{s * 0.28:.1f} 33,{s * 0.72:.1f} 39,{s * 0.48:.1f}"
              fill="none" stroke="{t["accent"]}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>
    <circle cx="28" cy="{s * 0.28:.1f}" r="2.4" fill="{t["accent"]}"/>
    <circle cx="33" cy="{s * 0.72:.1f}" r="2.4" fill="{t["block_text"]}"/>
  </g>"""


def pill(
    x: float,
    y: float,
    w: float,
    h: float,
    label: str,
    fill: str,
    border: str,
    text_color: str,
    font_size: float = 11.5,
    mono: bool = True,
) -> str:
    ff = FONT_MONO if mono else FONT_SANS
    ty = y + h / 2 + font_size * 0.34
    return (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" '
        f'fill="{fill}" stroke="{border}" stroke-width="1"/>'
        f'<text x="{x + w / 2:.1f}" y="{ty:.1f}" text-anchor="middle" '
        f'font-family=\'{ff}\' font-size="{font_size}" font-weight="600" '
        f'fill="{text_color}">{escape(label)}</text>'
    )


def build_hero(theme_name: str) -> str:
    t = THEMES[theme_name]
    pid = f"dots-hero-{theme_name}"

    turns = [(1, 18), (2, 34), (3, 52), (4, 66), (5, 74), (6, 90), (7, 96)]
    pts = [(tn, val, 618 + i * 76, 184 - val * 0.90) for i, (tn, val) in enumerate(turns)]
    poly_line = " ".join(f"{px:.1f},{py:.1f}" for _, _, px, py in pts)
    area_pts = f"{pts[0][2]:.1f},184 " + poly_line + f" {pts[-1][2]:.1f},184"
    thresh_y = 184 - 80 * 0.90

    dots_svg = []
    for tn, val, px, py in pts:
        color = t["block_text"] if tn == 5 else (t["accent"] if tn == 6 else t["text_secondary"])
        r = 4.2 if tn in (5, 6) else 3.0
        dots_svg.append(
            f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{r}" fill="{color}" stroke="{t["surface"]}" stroke-width="1.5"/>'
            f'<text x="{px:.1f}" y="202" text-anchor="middle" font-family=\'{FONT_MONO}\' font-size="11.5" fill="{t["text_muted"]}">T{tn}</text>'
        )

    rows = [
        ("Cache Bust Cliff", "hit 74.6% -> 18.2%", "1 event", t["block_fill"], t["block_border"], t["block_text"]),
        ("Compaction Point", "turn 6 · 90,000 tok", "save 72.2k (17.6%)", t["accent_fill"], t["accent_border"], t["accent"]),
        ("Retry Loop", "turn 3 · 4x ['Bash']", "1 loop flagged", t["accent_fill"], t["accent_border"], t["accent"]),
        ("Audit Boundary", "Claude · Codex · Cursor", "0 net · 0 writes", t["pass_fill"], t["pass_border"], t["pass_text"]),
    ]
    table_svg = []
    for idx, (sig, trig, badge_txt, bf, bb, bt) in enumerate(rows):
        ry = 248 + idx * 30
        if idx > 0:
            table_svg.append(f'<line x1="576" y1="{ry - 16}" x2="1104" y2="{ry - 16}" stroke="{t["border"]}" stroke-width="1"/>')
        table_svg.append(
            f'<text x="576" y="{ry}" font-family=\'{FONT_SANS}\' font-size="12.5" font-weight="600" fill="{t["text_primary"]}">{escape(sig)}</text>'
            f'<text x="720" y="{ry}" font-family=\'{FONT_MONO}\' font-size="11.5" fill="{t["text_secondary"]}">{escape(trig)}</text>'
            + pill(946, ry - 14, 158, 22, badge_txt, bf, bb, bt, 11.5, True)
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1160 400" role="img" aria-label="agent-token-forensics — Read-only offline JSONL forensics">
  <title>agent-token-forensics — Read-only offline JSONL forensics</title>
  <desc>Editorial overview and prompt-cache telemetry instrument for agent-token-forensics.</desc>
  <defs>{dot_grid_defs(pid, t)}</defs>

  <rect x="0.5" y="0.5" width="1159" height="399" rx="16" fill="{t["canvas"]}" stroke="{t["border"]}" stroke-width="1"/>
  <rect x="1" y="1" width="1158" height="398" rx="15" fill="url(#{pid})"/>

  {oscilloscope_mark(36, 36, 48, t)}
  <text x="98" y="59" font-family='{FONT_SANS}' font-size="25" font-weight="700" letter-spacing="-0.02em" fill="{t["text_primary"]}">agent-token-forensics</text>
  <text x="98" y="81" font-family='{FONT_MONO}' font-size="12" font-weight="600" fill="{t["accent"]}">v0.1.1 · PyPI · MIT · stdio MCP</text>

  <text x="36" y="128" font-family='{FONT_SANS}' font-size="14" fill="{t["text_secondary"]}">Read-only offline JSONL forensics pinpointing prompt-cache</text>
  <text x="36" y="150" font-family='{FONT_SANS}' font-size="14" fill="{t["text_secondary"]}">bust cliffs, compaction inflections, and tool retry loops.</text>

  {pill(36, 174, 156, 26, "Python 3.10+ stdlib", t["surface"], t["border"], t["text_primary"], 11.5)}
  {pill(200, 174, 74, 26, "0 deps", t["surface"], t["border"], t["text_primary"], 11.5)}
  {pill(282, 174, 124, 26, "0 net · 0 disk", t["pass_fill"], t["pass_border"], t["pass_text"], 11.5)}
  {pill(414, 174, 88, 26, "39 tests", t["surface"], t["border"], t["text_primary"], 11.5)}

  <rect x="36" y="222" width="492" height="148" rx="12" fill="{t["surface"]}" stroke="{t["border"]}" stroke-width="1"/>
  <rect x="36" y="222" width="492" height="34" rx="12" fill="{t["elevated"]}"/>
  <rect x="36" y="244" width="492" height="12" fill="{t["elevated"]}"/>
  <line x1="36" y1="256" x2="528" y2="256" stroke="{t["border"]}" stroke-width="1"/>
  <text x="52" y="243" font-family='{FONT_MONO}' font-size="11.5" font-weight="600" fill="{t["text_secondary"]}">quickstart · pure stdlib CLI &amp; MCP</text>
  {pill(428, 228, 86, 22, "read-only", t["accent_fill"], t["accent_border"], t["accent"], 11.5)}

  <text x="52" y="286" font-family='{FONT_MONO}' font-size="12.5" font-weight="600" fill="{t["accent"]}">$</text>
  <text x="68" y="286" font-family='{FONT_MONO}' font-size="12.5" fill="{t["text_primary"]}">pip install agent-token-forensics</text>
  <text x="52" y="312" font-family='{FONT_MONO}' font-size="12.5" font-weight="600" fill="{t["accent"]}">$</text>
  <text x="68" y="312" font-family='{FONT_MONO}' font-size="12.5" fill="{t["text_primary"]}">uvx agent-token-forensics analyze --demo</text>
  <text x="52" y="338" font-family='{FONT_MONO}' font-size="12.5" font-weight="600" fill="{t["accent"]}">$</text>
  <text x="68" y="338" font-family='{FONT_MONO}' font-size="12.5" fill="{t["text_secondary"]}">agent-token-forensics mcp-serve</text>

  <rect x="556" y="28" width="568" height="344" rx="12" fill="{t["surface"]}" stroke="{t["border"]}" stroke-width="1"/>
  <rect x="556" y="28" width="568" height="36" rx="12" fill="{t["elevated"]}"/>
  <rect x="556" y="52" width="568" height="12" fill="{t["elevated"]}"/>
  <line x1="556" y1="64" x2="1124" y2="64" stroke="{t["border"]}" stroke-width="1"/>
  <text x="576" y="50" font-family='{FONT_MONO}' font-size="12" font-weight="600" fill="{t["text_primary"]}">prompt-cache telemetry · built-in demo (7 turns)</text>
  {pill(996, 35, 112, 22, "410.3k ctx tok", t["accent_fill"], t["accent_border"], t["accent"], 11.5)}

  <line x1="576" y1="94" x2="1104" y2="94" stroke="{t["chart_grid"]}" stroke-width="1"/>
  <line x1="576" y1="139" x2="1104" y2="139" stroke="{t["chart_grid"]}" stroke-width="1"/>
  <line x1="576" y1="184" x2="1104" y2="184" stroke="{t["border"]}" stroke-width="1"/>

  <line x1="576" y1="{thresh_y:.1f}" x2="1104" y2="{thresh_y:.1f}" stroke="{t["accent"]}" stroke-width="1.2" stroke-dasharray="5 4"/>
  <text x="576" y="{thresh_y - 5:.1f}" font-family='{FONT_MONO}' font-size="11.5" font-weight="600" fill="{t["accent"]}">80k compact threshold</text>

  <polygon points="{area_pts}" fill="{t["chart_area"]}"/>
  <polyline points="{poly_line}" fill="none" stroke="{t["accent"]}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
  {"".join(dots_svg)}

  {pill(828, 74, 118, 22, "T5 cache bust", t["block_fill"], t["block_border"], t["block_text"], 11.5)}
  {pill(968, 74, 136, 22, "T6 compact 90k", t["accent_fill"], t["accent_border"], t["accent"], 11.5)}

  <line x1="556" y1="214" x2="1124" y2="214" stroke="{t["border"]}" stroke-width="1"/>
  <text x="576" y="230" font-family='{FONT_MONO}' font-size="11.5" font-weight="600" fill="{t["text_muted"]}">SIGNAL</text>
  <text x="720" y="230" font-family='{FONT_MONO}' font-size="11.5" font-weight="600" fill="{t["text_muted"]}">TRIGGER / SCOPE</text>
  <text x="946" y="230" font-family='{FONT_MONO}' font-size="11.5" font-weight="600" fill="{t["text_muted"]}">FINDING</text>

  {"".join(table_svg)}
</svg>
"""


def build_architecture(theme_name: str) -> str:
    t = THEMES[theme_name]
    pid = f"dots-arch-{theme_name}"
    aid = f"arrow-arch-{theme_name}"

    def col_icon(kind: str, x: int, y: int) -> str:
        stroke = t["accent"] if kind == "engine" else t["text_primary"]
        fill = t["accent_fill"] if kind == "engine" else t["elevated"]
        border = t["accent_border"] if kind == "engine" else t["border"]
        if kind == "discover":
            glyph = f'<path d="M{x+9} {y+11} h7 l2 3 h11 v13 h-20 z" fill="none" stroke="{stroke}" stroke-width="1.6" stroke-linejoin="round"/>'
        elif kind == "engine":
            glyph = f'<polyline points="{x+8},{y+21} {x+14},{y+21} {x+17},{y+11} {x+21},{y+26} {x+24},{y+16} {x+30},{y+16}" fill="none" stroke="{stroke}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/>'
        else:
            glyph = (
                f'<rect x="{x+9}" y="{y+10}" width="20" height="17" rx="3" fill="none" stroke="{stroke}" stroke-width="1.6"/>'
                f'<polyline points="{x+13},{y+16} {x+17},{y+19} {x+13},{y+22}" fill="none" stroke="{stroke}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/>'
                f'<line x1="{x+20}" y1="{y+22}" x2="{x+25}" y2="{y+22}" stroke="{stroke}" stroke-width="1.6" stroke-linecap="round"/>'
            )
        return f'<rect x="{x}" y="{y}" width="38" height="38" rx="8" fill="{fill}" stroke="{border}" stroke-width="1"/>' + glyph

    def item_box(x: int, y: int, w: int, title: str, detail: str, accent_tint: bool = False) -> str:
        border = t["accent_border"] if accent_tint else t["border"]
        return (
            f'<rect x="{x}" y="{y}" width="{w}" height="48" rx="6" fill="{t["elevated"]}" stroke="{border}" stroke-width="1"/>'
            f'<text x="{x + 12}" y="{y + 20}" font-family=\'{FONT_SANS}\' font-size="12.5" font-weight="600" fill="{t["text_primary"]}">{escape(title)}</text>'
            f'<text x="{x + 12}" y="{y + 38}" font-family=\'{FONT_MONO}\' font-size="11.5" fill="{t["text_secondary"]}">{escape(detail)}</text>'
        )

    col1_items = [
        ("Auto-Discovery Roots", "~/.claude ~/.codex ~/.cursor ~/.gemini"),
        ("Multi-Vendor Schemas", "Anthropic · OpenAI · Gemini · Antigravity"),
        ("Resilient Line Streamer", "UTF-8 errors=\"replace\", skips bad JSONL"),
        ("Strict Read-Only I/O", "Zero temp files, zero writes, zero locks"),
    ]
    col2_items = [
        ("Cache-Bust Cliff Detector", "Flags warm >=70% hit collapse to <30%"),
        ("Compaction Inflection Finder", "Default --compact-threshold 80,000 tok"),
        ("Retry-Loop Ranker", "Flags >=3 consecutive identical tool calls"),
        ("Effective Cache & USD Math", "Apparent vs effective hit + savings model"),
    ]
    col3_items = [
        ("Deterministic CLI Reports", "--markdown tables · --json CI budgets"),
        ("Stdio MCP Server", "mcp-serve · analyze_transcripts (RO)"),
        ("Capability Introspection", "forensics_about · schema & privacy proof"),
        ("Predictable Exit Codes", "0 clean / empty dir · 2 missing path"),
    ]

    def render_col(x: int, title: str, step_badge: str, kind: str, items: list[tuple[str, str]], highlight: bool = False) -> str:
        card_border = t["accent_border"] if highlight else t["border"]
        badge_fill = t["accent_fill"] if highlight else t["elevated"]
        badge_border = t["accent_border"] if highlight else t["border"]
        badge_text = t["accent"] if highlight else t["text_secondary"]
        out = [
            f'<rect x="{x}" y="98" width="336" height="304" rx="12" fill="{t["surface"]}" stroke="{card_border}" stroke-width="1"/>',
            col_icon(kind, x + 16, 114),
            f'<text x="{x + 66}" y="130" font-family=\'{FONT_SANS}\' font-size="15" font-weight="600" fill="{t["text_primary"]}">{escape(title)}</text>',
            pill(x + 66, 136, 98, 20, step_badge, badge_fill, badge_border, badge_text, 11.5),
        ]
        for idx, (it_title, it_det) in enumerate(items):
            out.append(item_box(x + 16, 170 + idx * 56, 304, it_title, it_det, accent_tint=highlight and idx == 0))
        return "\n  ".join(out)

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1160 480" role="img" aria-label="agent-token-forensics Read-Only Offline Pipeline Architecture">
  <title>agent-token-forensics — Read-Only Offline Pipeline Architecture</title>
  <desc>Three-stage read-only offline pipeline: JSONL Discovery, Offline Forensics Engine, and Deterministic Outputs and MCP Server.</desc>
  <defs>
    {dot_grid_defs(pid, t)}
    <marker id="{aid}" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M 1 1.5 L 9 5 L 1 8.5 z" fill="{t["accent"]}"/>
    </marker>
  </defs>

  <rect x="0.5" y="0.5" width="1159" height="479" rx="16" fill="{t["canvas"]}" stroke="{t["border"]}" stroke-width="1"/>
  <rect x="1" y="1" width="1158" height="478" rx="15" fill="url(#{pid})"/>

  <text x="36" y="48" font-family='{FONT_SANS}' font-size="22" font-weight="700" letter-spacing="-0.02em" fill="{t["text_primary"]}">Read-Only Offline Forensics Pipeline</text>
  <text x="36" y="72" font-family='{FONT_SANS}' font-size="13.5" fill="{t["text_secondary"]}">Pure Python 3.10+ stdlib · Zero external dependencies, zero outbound sockets, zero disk writes.</text>
  {pill(976, 30, 148, 26, "offline · read-only", t["pass_fill"], t["pass_border"], t["pass_text"], 11.5)}

  {render_col(36, "JSONL Discovery", "stage 01", "discover", col1_items, highlight=False)}
  {render_col(412, "Forensics Engine", "stage 02", "engine", col2_items, highlight=True)}
  {render_col(788, "Outputs & MCP", "stage 03", "output", col3_items, highlight=False)}

  <line x1="374" y1="250" x2="408" y2="250" stroke="{t["accent"]}" stroke-width="1.8" marker-end="url(#{aid})"/>
  <line x1="750" y1="250" x2="784" y2="250" stroke="{t["accent"]}" stroke-width="1.8" marker-end="url(#{aid})"/>

  <rect x="36" y="422" width="1088" height="36" rx="6" fill="{t["surface"]}" stroke="{t["border"]}" stroke-width="1"/>
  <text x="580" y="444" text-anchor="middle" font-family='{FONT_MONO}' font-size="12" fill="{t["text_secondary"]}">GUARANTEES: Python 3.10+ stdlib · 0 runtime deps · 0 network calls · 0 disk writes · 39 unit tests passing</text>
</svg>
"""


def build_demo(theme_name: str) -> str:
    t = THEMES[theme_name]
    pid = f"dots-demo-{theme_name}"

    term_lines = [
        ("$ agent-token-forensics analyze --demo", t["accent"], "700"),
        ("[demo] Analyzing built-in sample transcript (7 turns)...", t["text_muted"], "400"),
        ("=== Agent Token & Quota Burn Forensics ===", t["text_primary"], "700"),
        ("Files: 1 | Turns: 7 | Est. Cost: $0.5214", t["text_primary"], "400"),
        ("Context: 410,300 (cache_read=306,000, hit_ratio=74.6%)", t["text_secondary"], "400"),
        ("Output Tokens: 5,350", t["text_secondary"], "400"),
        ("Compaction Savings (threshold=80,000): 17.6% (~$0.0359)", t["pass_text"], "700"),
        ("Cache Busts Detected: 1 | Retry Loops: 1", t["accent"], "700"),
        ("", t["text_secondary"], "400"),
        ("Compaction Inflection Points:", t["text_primary"], "700"),
        ("  - <built-in-demo>: turn 6 (ctx=90,000, save=72,200 tok)", t["text_secondary"], "400"),
        ("Retry Loops Detected:", t["block_text"], "700"),
        ("  - <built-in-demo> turn 3: 4x repeated ['Bash']", t["accent"], "400"),
    ]
    lines_svg = []
    y = 90
    for txt, col, wt in term_lines:
        if txt:
            lines_svg.append(
                f'<text x="48" y="{y}" font-family=\'{FONT_MONO}\' font-size="12.5" font-weight="{wt}" fill="{col}">{escape(txt)}</text>'
            )
        y += 22

    findings = [
        ("Cache Bust Cliff", "1 EVENT", t["block_fill"], t["block_border"], t["block_text"], "Warm prompt cache collapsed below", "30% hit ratio; inspect prefix churn."),
        ("Compaction Inflection", "TURN 6", t["accent_fill"], t["accent_border"], t["accent"], "Context crossed 80k at 90,000 tok;", "72,200 tokens (17.6%) recoverable."),
        ("Retry Loop Flagged", "4x BASH", t["accent_fill"], t["accent_border"], t["accent"], "Consecutive identical ['Bash'] calls", "at turn 3 inflating cached tail."),
    ]
    cards_svg = []
    cy = 78
    for title, tag, bf, bb, bt, l1, l2 in findings:
        cards_svg.append(
            f'<rect x="808" y="{cy}" width="308" height="86" rx="6" fill="{t["elevated"]}" stroke="{t["border"]}" stroke-width="1"/>'
            f'<text x="822" y="{cy + 24}" font-family=\'{FONT_SANS}\' font-size="13.5" font-weight="600" fill="{t["text_primary"]}">{escape(title)}</text>'
            + pill(1026, cy + 10, 78, 22, tag, bf, bb, bt, 11.5)
            + f'<text x="822" y="{cy + 48}" font-family=\'{FONT_SANS}\' font-size="12.5" fill="{t["text_secondary"]}">{escape(l1)}</text>'
            + f'<text x="822" y="{cy + 68}" font-family=\'{FONT_SANS}\' font-size="12.5" fill="{t["text_secondary"]}">{escape(l2)}</text>'
        )
        cy += 98

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1160 400" role="img" aria-label="agent-token-forensics verified CLI demo output">
  <title>agent-token-forensics — Verified CLI Demo Output</title>
  <desc>Verified CLI output from agent-token-forensics analyze --demo paired with diagnostic findings.</desc>
  <defs>{dot_grid_defs(pid, t)}</defs>

  <rect x="0.5" y="0.5" width="1159" height="399" rx="16" fill="{t["canvas"]}" stroke="{t["border"]}" stroke-width="1"/>
  <rect x="1" y="1" width="1158" height="398" rx="15" fill="url(#{pid})"/>

  <rect x="28" y="24" width="744" height="352" rx="12" fill="{t["surface"]}" stroke="{t["border"]}" stroke-width="1"/>
  <rect x="28" y="24" width="744" height="36" rx="12" fill="{t["elevated"]}"/>
  <rect x="28" y="48" width="744" height="12" fill="{t["elevated"]}"/>
  <line x1="28" y1="60" x2="772" y2="60" stroke="{t["border"]}" stroke-width="1"/>
  <text x="48" y="46" font-family='{FONT_MONO}' font-size="12" font-weight="600" fill="{t["text_primary"]}">agent-token-forensics — verified CLI capture</text>
  {pill(644, 31, 112, 22, "v0.1.1 · exit 0", t["pass_fill"], t["pass_border"], t["pass_text"], 11.5)}

  {"".join(lines_svg)}

  <rect x="792" y="24" width="340" height="352" rx="12" fill="{t["surface"]}" stroke="{t["border"]}" stroke-width="1"/>
  <rect x="792" y="24" width="340" height="36" rx="12" fill="{t["elevated"]}"/>
  <rect x="792" y="48" width="340" height="12" fill="{t["elevated"]}"/>
  <line x1="792" y1="60" x2="1132" y2="60" stroke="{t["border"]}" stroke-width="1"/>
  <text x="808" y="46" font-family='{FONT_SANS}' font-size="13.5" font-weight="600" fill="{t["text_primary"]}">Diagnostic Callouts</text>
  {pill(1030, 31, 86, 22, "3 signals", t["accent_fill"], t["accent_border"], t["accent"], 11.5)}

  {"".join(cards_svg)}
</svg>
"""


def build_banner(theme_name: str) -> str:
    t = THEMES[theme_name]
    pid = f"dots-banner-{theme_name}"
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1160 180" role="img" aria-label="agent-token-forensics">
  <title>agent-token-forensics</title>
  <desc>Read-only offline JSONL forensics pinpointing prompt-cache bust cliffs, compaction inflections, and retry loops.</desc>
  <defs>{dot_grid_defs(pid, t)}</defs>
  <rect x="0.5" y="0.5" width="1159" height="179" rx="16" fill="{t["canvas"]}" stroke="{t["border"]}" stroke-width="1"/>
  <rect x="1" y="1" width="1158" height="178" rx="15" fill="url(#{pid})"/>

  {oscilloscope_mark(36, 44, 56, t)}
  <text x="110" y="72" font-family='{FONT_SANS}' font-size="26" font-weight="700" letter-spacing="-0.02em" fill="{t["text_primary"]}">agent-token-forensics</text>
  <text x="110" y="98" font-family='{FONT_SANS}' font-size="14" fill="{t["text_secondary"]}">Read-only offline JSONL forensics for prompt-cache cliffs, compaction inflections &amp; retry loops.</text>

  {pill(110, 118, 126, 24, "Python 3.10+", t["surface"], t["border"], t["text_primary"], 11.5)}
  {pill(244, 118, 124, 24, "0 deps · 0 net", t["pass_fill"], t["pass_border"], t["pass_text"], 11.5)}
  {pill(376, 118, 92, 24, "stdio MCP", t["accent_fill"], t["accent_border"], t["accent"], 11.5)}

  <rect x="756" y="64" width="368" height="52" rx="12" fill="{t["surface"]}" stroke="{t["border"]}" stroke-width="1"/>
  <text x="776" y="94" font-family='{FONT_MONO}' font-size="12.5" font-weight="600" fill="{t["accent"]}">$</text>
  <text x="792" y="94" font-family='{FONT_MONO}' font-size="12.5" fill="{t["text_primary"]}">uvx agent-token-forensics analyze --demo</text>
</svg>
"""


def build_badge(key: str, value: str, value_color: str, value_bg: str, key_w: int, val_w: int) -> str:
    total_w = key_w + val_w
    cid = f"r-atf-{key}"
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{total_w}" height="24" viewBox="0 0 {total_w} 24" role="img" aria-label="{escape(key)}: {escape(value)}">
  <title>{escape(key)}: {escape(value)}</title>
  <clipPath id="{cid}"><rect width="{total_w}" height="24" rx="6" fill="#fff"/></clipPath>
  <g clip-path="url(#{cid})">
    <rect width="{key_w}" height="24" fill="#161b22"/>
    <rect x="{key_w}" width="{val_w}" height="24" fill="{value_bg}"/>
    <line x1="{key_w}" y1="0" x2="{key_w}" y2="24" stroke="#30363d" stroke-width="1"/>
  </g>
  <rect x="0.5" y="0.5" width="{total_w - 1}" height="23" rx="5.5" fill="none" stroke="#30363d" stroke-width="1"/>
  <g font-family='{FONT_MONO}' font-size="11.5" font-weight="600" text-anchor="middle">
    <text x="{key_w / 2:.1f}" y="16" fill="#9198a1">{escape(key)}</text>
    <text x="{key_w + val_w / 2:.1f}" y="16" fill="{value_color}">{escape(value)}</text>
  </g>
</svg>
"""


def main() -> None:
    for theme in ("dark", "light"):
        (ASSETS_DIR / f"hero-{theme}.svg").write_text(build_hero(theme), encoding="utf-8")
        (ASSETS_DIR / f"architecture-{theme}.svg").write_text(build_architecture(theme), encoding="utf-8")
        (ASSETS_DIR / f"demo-{theme}.svg").write_text(build_demo(theme), encoding="utf-8")
        (ASSETS_DIR / f"banner-{theme}.svg").write_text(build_banner(theme), encoding="utf-8")

    badges = {
        "badge-python.svg": ("python", "3.10+", "#d29922", "#1c2128", 60, 56),
        "badge-deps.svg": ("deps", "0 stdlib", "#3fb950", "#1c2128", 48, 76),
        "badge-tests.svg": ("tests", "39 passing", "#3fb950", "#1c2128", 54, 92),
        "badge-platforms.svg": ("os", "win · linux · macos", "#f0f6fc", "#1c2128", 36, 158),
        "badge-license.svg": ("license", "MIT", "#d29922", "#1c2128", 66, 44),
    }
    for fname, args in badges.items():
        (ASSETS_DIR / fname).write_text(build_badge(*args), encoding="utf-8")

    print("Generated all agent-token-forensics Monograph SVG assets.")


if __name__ == "__main__":
    main()
