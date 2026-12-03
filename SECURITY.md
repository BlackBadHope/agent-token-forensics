# Security Policy

## Supported Versions

| Version | Supported |
| --- | --- |
| `0.2.x` | Yes |
| `< 0.2.0` | No — please upgrade to `0.2.0`+ |

## Reporting a Vulnerability

Please **do not** open a public GitHub issue for suspected security vulnerabilities.

Instead, report vulnerabilities privately via **GitHub Security Advisories** ("Report a vulnerability" on the repository's **Security** tab) at:

- <https://github.com/BlackBadHope/agent-token-forensics/security/advisories/new>

Include the affected version, OS/environment, reproduction steps or minimal PoC, and potential impact. We aim to acknowledge reports within 72 hours and coordinate a fix before public disclosure.

## Security Boundaries (`v0.2.0`)

- **Read-Only & Zero-Network**: Both the CLI and MCP server perform strictly local read-only JSONL parsing with zero telemetry and zero outbound network requests.
- **MCP Root Allowlist & Anti-Oracle**: `analyze_transcripts` canonicalizes the requested `path` and verifies `Path.resolve().is_relative_to(...)` against explicit allowed transcript roots (`~/.claude`, `~/.codex`, `~/.cursor`, `~/.gemini`, plus `AGENT_TOKEN_FORENSICS_ALLOWED_ROOTS` or `--allow-root`) **before** checking file existence, preventing arbitrary filesystem probing and symlink escapes.
- **Bounded Resource Caps**: Directory scans enforce default caps (`max_files=256`, `max_total_bytes=64 MiB`, configurable via `--max-files` / `--max-bytes`) and disable symlink traversal (`followlinks=False`) to prevent recursive crawl DoS.
