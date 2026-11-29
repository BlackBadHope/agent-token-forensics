---
name: agent-token-forensics
description: Read-only JSONL token, prompt-cache busting, compaction-point, and retry-loop forensics for Claude Code, Codex CLI, Cursor, Gemini, and Antigravity. Finds exact context bloat turns and estimates 28-55% quota savings with zero dependencies and zero network calls.
---

# Agent Token & Quota Burn Forensics

Use this skill to audit why an AI coding session burned through API budget or hit rate limits. It scans local JSONL session transcripts strictly read-only (zero writes, zero network calls, Python 3.10+ stdlib only) and outputs concrete cost-saving actions.

## Supported Transcript Schemas

- Claude Code / Anthropic (`usage.input_tokens`, `cache_read_input_tokens`, `cache_creation_input_tokens`)
- Codex CLI / OpenAI / Cursor (`prompt_tokens`, `completion_tokens`, `prompt_tokens_details.cached_tokens`)
- Gemini (`usageMetadata.promptTokenCount`, `candidatesTokenCount`, `cachedContentTokenCount`)
- Flat JSONL logs (`input_tokens`, `output_tokens`, `cache_read_tokens`)

## What It Detects

1. **Compaction inflection points:** pinpoints the exact turn where context crosses `--compact-threshold` (default `80000` tokens) and calculates saveable context tokens and estimated USD savings.
2. **Prompt-cache busts:** detects turns where a warm prompt cache (`>= 70%` hit ratio) collapses below `30%`.
3. **Retry loops:** flags `>= 3` consecutive identical tool-call sequences that burn tokens without progress.
4. **Top tool bloat:** ranks tools by attributed token spend.

## Self-Contained Script Usage

Run `scripts/token_forensics.py` (Python 3.10+ stdlib only, strictly read-only, zero network calls):

```bash
# Compact forensic summary across a directory of JSONL logs
python scripts/token_forensics.py analyze ./session-logs

# Machine-readable JSON with custom 60k compaction threshold
python scripts/token_forensics.py analyze ./transcript.jsonl --compact-threshold 60000 --json

# Markdown table report ready to paste into team reviews
python scripts/token_forensics.py analyze ./session-logs --markdown
```
