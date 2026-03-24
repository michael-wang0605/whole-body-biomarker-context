# Claw4S submission plan

## Positioning statement

An executable whole-body biomarker context engine that transforms heterogeneous lab and lifestyle data into ranked physiological hypotheses, prioritized follow-up testing, and evidence-grounded rationale.

## Rubric mapping

### Executability (25%)
- Deterministic scripts:
  - `scripts/generate_report.py`
  - `scripts/run_eval.py`
- Structured input/output schema

### Reproducibility (25%)
- Fixed benchmark cases in `eval/cases/`
- Deterministic scoring in `references/eval-spec.md`

### Scientific rigor (20%)
- System-by-system framework
- Observation vs inference separation
- Missing-data and confounder handling

### Generalizability (15%)
- Multi-system design (not single-disease)
- Extensible marker mapping and hypothesis rules

### Clarity for agents (15%)
- Clear SKILL.md workflow
- Explicit output template and safety boundaries

## What to include in research note

1. Problem statement: static lab interpretation is fragmented.
2. Method: deterministic rule-based triage + evidence retrieval.
3. Benchmark design: case format, metrics, keep/discard loop.
4. Results: current benchmark metrics + failure analysis.
5. Limitations: synthetic benchmark, no clinical validation.
6. Future work: clinician-reviewed datasets, prospective validation.

## Real-world readiness checklist

- Add unit conversion table + robust parsing
- Add medication confounder table
- Add age/sex-specific reference profile support
- Add contradiction-aware evidence scoring
- Expand benchmark to 100+ de-identified cases
- Run clinician review pass on outputs
