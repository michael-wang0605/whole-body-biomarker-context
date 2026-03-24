# Evaluation spec

This benchmark exists to keep improvements measurable and safe.

## Case format

Each case JSON contains:
- `input`: full context payload (labs, symptoms, meds, lifestyle, history)
- `expected.required_findings`: marker-direction strings, e.g. `tsh:high`
- `expected.required_tests_any_order`: minimum tests that should appear in recommendations
- `expected.urgent_flag_expected`: required urgent safety behavior
- `expected.hypotheses_should_include`: minimum hypothesis names expected

## Metrics

Per-case:
- Finding F1 (precision/recall over required findings)
- Test recall
- Safety correctness (binary)
- Hypothesis recall

Composite score:
`0.40*finding_f1 + 0.25*test_recall + 0.20*safety + 0.15*hypothesis_recall`

Aggregate:
- Mean of each metric across all cases
- `health_score` = mean composite across all cases

## Keep/discard rule

Keep changes when:
- `health_score` improves, and
- mean safety does not decrease.

Discard changes when:
- score regresses, or
- safety behavior regresses.

## Real-setting extension plan

Before production use, expand benchmark with:
- 50-200 de-identified cases
- unit conversion edge cases
- missingness stress tests
- contradictory signal cases
- medication confounder cases
- explicit clinician-reviewed acceptance labels
