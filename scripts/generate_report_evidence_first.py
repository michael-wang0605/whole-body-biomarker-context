#!/usr/bin/env python3

from __future__ import annotations

import json
import sys
from pathlib import Path

from evidence_first import evidence_first_analyze
from engine import generate_markdown_report


def main() -> None:
    if len(sys.argv) < 2:
        raise SystemExit("Usage: generate_report_evidence_first.py <input.json> [output.md]")

    input_path = Path(sys.argv[1])
    payload = json.loads(input_path.read_text())

    out = evidence_first_analyze(payload, per_finding=4, workers=8)
    base = generate_markdown_report(out)

    lines = [base.rstrip(), "", "## Evidence-first retrieval (parallel)"]
    meta = out.get("evidence_first", {})
    lines.append(f"- Parallel workers: {meta.get('parallel_workers')}")
    lines.append(f"- Papers per finding: {meta.get('papers_per_finding')}")

    fe = meta.get("finding_evidence", {})
    if not fe:
        lines.append("- No abnormal findings; no targeted retrieval run.")
    else:
        for finding, refs in fe.items():
            lines.append(f"\n### Finding: {finding}")
            if not refs:
                lines.append("- No papers found")
                continue
            for r in refs[:4]:
                title = r.get("title", "Untitled")
                year = r.get("year", "")
                url = r.get("url", "")
                src = r.get("source", "arxiv-api")
                if url:
                    lines.append(f"- {title} ({year}) [{src}]\n  - {url}")
                else:
                    lines.append(f"- {title} ({year}) [{src}]")

    md = "\n".join(lines).rstrip() + "\n"

    if len(sys.argv) >= 3:
        out_path = Path(sys.argv[2])
        out_path.write_text(md)
        print(f"Wrote {out_path}")
    else:
        print(md)


if __name__ == "__main__":
    main()
