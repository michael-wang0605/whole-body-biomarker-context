#!/usr/bin/env python3
"""Generate report with mandatory paper citations.

Usage:
  python3 generate_report_with_evidence.py <input.json> [output.md]
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from engine import analyze, generate_markdown_report
from evidence import evidence_for_hypotheses


def main() -> None:
    if len(sys.argv) < 2:
        raise SystemExit("Usage: generate_report_with_evidence.py <input.json> [output.md]")

    input_path = Path(sys.argv[1])
    payload = json.loads(input_path.read_text())

    analysis = analyze(payload)
    base = generate_markdown_report(analysis)

    evidence = evidence_for_hypotheses(analysis.get("hypotheses", []), limit_per_hypothesis=3)

    lines = [base.rstrip(), "", "## Paper citations by identified problem"]
    if not evidence:
        lines.append("- No hypotheses identified, so no targeted citations generated.")
    else:
        for hyp, refs in evidence.items():
            lines.append(f"\n### {hyp}")
            if not refs:
                lines.append("- No relevant citations found.")
                continue
            for r in refs:
                title = r.get("title", "Untitled")
                year = r.get("year", "")
                url = r.get("url", "")
                src = r.get("source", "unknown")
                if url:
                    lines.append(f"- {title} ({year}) [{src}]\n  - {url}")
                else:
                    lines.append(f"- {title} ({year}) [{src}]")

    out = "\n".join(lines).rstrip() + "\n"

    if len(sys.argv) >= 3:
        output_path = Path(sys.argv[2])
        output_path.write_text(out)
        print(f"Wrote {output_path}")
    else:
        print(out)


if __name__ == "__main__":
    main()
