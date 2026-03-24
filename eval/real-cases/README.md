# Real-case evaluation workflow (de-identified)

Use this folder to evaluate performance on real bloodwork cases while preserving privacy.

## Folder structure

- `inputs/` — de-identified case payloads (`case-xxx.json`)
- `expected/` — clinician/reference labels (`case-xxx.expected.json`)
- `outputs/` — model outputs (`case-xxx.output.json`, `case-xxx.report.md`)
- `scores/` — per-case scoring artifacts

## Step 1: Create de-identified input case

Copy `case-template.input.json` and fill:
- symptoms/timeline
- lifestyle context
- medications/supplements
- history
- labs with value + unit + reference range

Rules:
- Remove names, emails, phone numbers, MRNs, exact birthdate, and addresses.
- Keep only age band (e.g., `18-25`, `26-35`).

## Step 2: Create expected labels (blind target)

Copy `case-template.expected.json` and fill:
- required findings
- required next tests
- urgent flag expectation
- expected hypotheses

Tip: Have expected labels written before checking model output.

## Step 3: Run model output

From `skills/whole-body-biomarker-context/scripts`:

```bash
python3 generate_report.py ../eval/real-cases/inputs/case-001.json ../eval/real-cases/outputs/case-001.report.md
```

Optional JSON output can be produced with a small wrapper or direct `engine.analyze` call.

## Step 4: Score case

Use `score_real_cases.py` to compare `inputs + expected + output`.

## Step 5: Review failure patterns

Log common misses:
- unit conversion issues
- confounder misses
- over-triggered hypotheses
- missed safety escalation

Use those to improve rules and rerun benchmark.
