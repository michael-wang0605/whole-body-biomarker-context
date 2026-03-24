#!/usr/bin/env python3
"""Generate analysis report from JSON input payload."""

from __future__ import annotations

import json
import sys
from pathlib import Path

from engine import analyze, generate_markdown_report


def main() -> None:
    if len(sys.argv) < 2:
        raise SystemExit("Usage: generate_report.py <input.json> [output.md]")

    input_path = Path(sys.argv[1])
    payload = json.loads(input_path.read_text())
    analysis = analyze(payload)
    md = generate_markdown_report(analysis)

    if len(sys.argv) >= 3:
        output_path = Path(sys.argv[2])
        output_path.write_text(md)
        print(f"Wrote {output_path}")
    else:
        print(md)


if __name__ == "__main__":
    main()
