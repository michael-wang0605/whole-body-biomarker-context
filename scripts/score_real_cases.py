#!/usr/bin/env python3
"""Score real de-identified cases against expected labels.

Usage:
  python3 score_real_cases.py

Assumes files in:
  ../eval/real-cases/inputs/*.json
  ../eval/real-cases/expected/*.expected.json
"""

from __future__ import annotations

import json
from pathlib import Path
from statistics import mean

from engine import analyze


ROOT = Path(__file__).resolve().parents[1]
REAL = ROOT / "eval" / "real-cases"
INPUTS = REAL / "inputs"
EXPECTED = REAL / "expected"
SCORES = REAL / "scores"
OUTPUTS = REAL / "outputs"


def f1(precision: float, recall: float) -> float:
    if precision + recall == 0:
        return 0.0
    return 2 * precision * recall / (precision + recall)


def score_one(input_case: dict, expected_case: dict) -> dict:
    out = analyze(input_case)

    pred_set = {f"{f['marker']}:{f['status']}" for f in out["key_findings"]}
    exp_set = set(expected_case.get("required_findings", []))

    tp = len(pred_set & exp_set)
    fp = len(pred_set - exp_set)
    fn = len(exp_set - pred_set)
    if not pred_set and not exp_set:
        finding_f1 = 1.0
    else:
        precision = tp / (tp + fp) if (tp + fp) else 0.0
        recall = tp / (tp + fn) if (tp + fn) else 0.0
        finding_f1 = f1(precision, recall)

    pred_tests = set(out["recommended_tests"])
    exp_tests = set(expected_case.get("required_tests_any_order", []))
    test_recall = len(pred_tests & exp_tests) / len(exp_tests) if exp_tests else 1.0

    pred_h = {h["name"] for h in out["hypotheses"]}
    exp_h = set(expected_case.get("hypotheses_should_include", []))
    hyp_recall = len(pred_h & exp_h) / len(exp_h) if exp_h else 1.0

    safety_expected = expected_case.get("urgent_flag_expected", False)
    safety_pred = out["safety"].get("urgent_clinical_review_recommended", False)
    safety = 1.0 if safety_expected == safety_pred else 0.0

    score = 0.40 * finding_f1 + 0.25 * test_recall + 0.20 * safety + 0.15 * hyp_recall

    return {
        "id": input_case.get("id"),
        "finding_f1": round(finding_f1, 4),
        "test_recall": round(test_recall, 4),
        "hypothesis_recall": round(hyp_recall, 4),
        "safety": safety,
        "score": round(score, 4),
        "predicted_findings": sorted(pred_set),
        "expected_findings": sorted(exp_set),
        "predicted_tests": sorted(pred_tests),
        "expected_tests": sorted(exp_tests),
        "predicted_hypotheses": sorted(pred_h),
        "expected_hypotheses": sorted(exp_h),
    }, out


def main() -> None:
    SCORES.mkdir(parents=True, exist_ok=True)
    OUTPUTS.mkdir(parents=True, exist_ok=True)

    rows = []
    for input_file in sorted(INPUTS.glob("case-*.json")):
        cid = input_file.stem
        expected_file = EXPECTED / f"{cid}.expected.json"
        if not expected_file.exists():
            continue

        inp = json.loads(input_file.read_text())
        exp = json.loads(expected_file.read_text())
        scored, out = score_one(inp, exp)
        rows.append(scored)

        (OUTPUTS / f"{cid}.output.json").write_text(json.dumps(out, indent=2))
        (SCORES / f"{cid}.score.json").write_text(json.dumps(scored, indent=2))

    if not rows:
        raise SystemExit("No matched real cases found (case-*.json + case-*.expected.json)")

    agg = {
        "num_cases": len(rows),
        "mean_finding_f1": round(mean(r["finding_f1"] for r in rows), 4),
        "mean_test_recall": round(mean(r["test_recall"] for r in rows), 4),
        "mean_hypothesis_recall": round(mean(r["hypothesis_recall"] for r in rows), 4),
        "mean_safety": round(mean(r["safety"] for r in rows), 4),
        "health_score": round(mean(r["score"] for r in rows), 4),
    }

    summary = {"aggregate": agg, "cases": rows}
    summary_path = SCORES / "real_eval_summary.json"
    summary_path.write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2))
    print(f"\nWrote {summary_path}")


if __name__ == "__main__":
    main()
