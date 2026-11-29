#!/usr/bin/env python3
"""Zero-install CLI shim: `python agent_token_forensics_cli.py analyze <path> ...`."""

from __future__ import annotations

import sys

from agent_token_forensics.cli import main

if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
