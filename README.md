# agent-token-forensics

[![CI](https://github.com/BlackBadHope/agent-token-forensics/actions/workflows/ci.yml/badge.svg)](https://github.com/BlackBadHope/agent-token-forensics/actions/workflows/ci.yml)

**Read-only JSONL token, prompt-cache, compaction-point, and retry-loop forensics for autonomous AI coding agents** (Claude Code, Codex CLI, Cursor, Gemini CLI, Antigravity).

Long agent sessions silently burn 30–55% of their quota on uncompacted context tails, broken prompt caches, and identical retry loops. `agent-token-forensics` inspects your local JSONL transcripts **strictly read-only** with **zero external dependencies** (pure Python 3.10+ stdlib, zero network calls) and pinpoints the exact turns costing you money.

- **Multi-vendor JSONL schema support:** Claude Code / Anthropic (`usage.input_tokens`, `cache_read_input_tokens`), OpenAI / Codex / Cursor (`prompt_tokens`, `prompt_tokens_details.cached_tokens`), Gemini (`usageMetadata`), and Antigravity flat transcripts.
- **Compaction inflection finder:** identifies the exact turn where context crosses `--compact-threshold` (default `80 000` tokens) and estimates realistic token & USD savings from compacting there.
- **Prompt-cache bust detector:** catches turns where a warm cache (`>=70%` hit ratio) suddenly collapses (`<30%`).
- **Retry-loop & tool-bloat forensics:** flags `>=3` consecutive identical tool invocations and ranks tools by attributed token burn.

---

## 60-Second Install

```bash
git clone https://github.com/BlackBadHope/agent-token-forensics
cd agent-token-forensics
python -m pip install --no-deps .
agent-token-forensics analyze ./transcripts --markdown
```

Or run directly with zero installation:

```bash
python agent_token_forensics_cli.py analyze ./session.jsonl --json
```

---

## Companion Tools

- **1-click MCP Skills & Paid Reliability Packs:** [Agensi Creator Storefront (BadBlackHope)](https://www.agensi.io/r/BLACKHOPE)
- **OS Process-Tree Killswitch:** [BlackBadHope/agent-killswitch](https://github.com/BlackBadHope/agent-killswitch)

## Development & Verification

```bash
ruff check agent_token_forensics agent_token_forensics_cli.py tests agensi-skill
python -m unittest discover -s tests -p "test_*.py" -v
```

## License

MIT — see [LICENSE](LICENSE).
