# whole-body-biomarker-context

Evidence-first, confounder-aware bloodwork triage skill.

## What it does
- Parses bloodwork + context
- Detects abnormal findings deterministically
- Runs hypothesis generation with confounder-aware precision gating
- Supports evidence-first retrieval with arXiv/alphaXiv integration hooks
- Includes reproducible eval harness and confounder stress tests

## Quick start
```bash
python3 scripts/run_eval.py
python3 scripts/score_confounders.py
python3 scripts/generate_report_evidence_first.py eval/sample-input.json eval/sample-report-evidence-first.md
```

## Safety
Educational decision-support only. Not diagnosis or treatment.
