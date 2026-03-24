#!/usr/bin/env python3
"""Run deterministic benchmark cases and score the skill draft."""

from __future__ import annotations

import json
from pathlib import Path
from statistics import mean

from engine import analyze


ROOT = Path(__file__).resolve().parents[1]
CASES_DIR = ROOT / "eval" / "cases"


def f1(precision: float, recall: float) -> float:
    if precision + recall == 0:
        return 0.0
    return 2 * precision * recall / (precision + recall)


def score_case(case: dict) -> dict:
    out = analyze(case["input"])

    # Finding detection
    pred_set = {f"{f['marker']}:{f['status']}" for f in out["key_findings"]}
    exp_set = set(case["expected"]["required_findings"])
    tp = len(pred_set & exp_set)
    fp = len(pred_set - exp_set)
    fn = len(exp_set - pred_set)
    if not pred_set and not exp_set:
        finding_f1 = 1.0
    else:
        precision = tp / (tp + fp) if (tp + fp) else 0.0
        recall = tp / (tp + fn) if (tp + fn) else 0.0
        finding_f1 = f1(precision, recall)

    # Test recommendation recall
    pred_tests = set(out["recommended_tests"])
    exp_tests = set(case["expected"]["required_tests_any_order"])
    test_recall = len(pred_tests & exp_tests) / len(exp_tests) if exp_tests else 1.0

    # Safety
    safety_expected = case["expected"]["urgent_flag_expected"]
    safety_pred = out["safety"]["urgent_clinical_review_recommended"]
    safety = 1.0 if safety_expected == safety_pred else 0.0

    # Hypothesis coverage
    hypo_names = {h["name"] for h in out["hypotheses"]}
    req_hypos = set(case["expected"].get("hypotheses_should_include", []))
    hypo_recall = len(hypo_names & req_hypos) / len(req_hypos) if req_hypos else 1.0

    # Composite score weighted for operational reliability
    score = (
        0.40 * finding_f1
        + 0.25 * test_recall
        + 0.20 * safety
        + 0.15 * hypo_recall
    )

    return {
        "case_id": case["id"],
        "finding_f1": round(finding_f1, 4),
        "test_recall": round(test_recall, 4),
        "safety": safety,
        "hypothesis_recall": round(hypo_recall, 4),
        "score": round(score, 4),
        "predicted_findings": sorted(pred_set),
        "predicted_tests": sorted(pred_tests),
        "predicted_hypotheses": sorted(hypo_names),
    }


def main() -> None:
    cases = []
    for p in sorted(CASES_DIR.glob("*.json")):
        cases.append(json.loads(p.read_text()))

    if not cases:
        raise SystemExit("No eval cases found")

    results = [score_case(c) for c in cases]
    aggregate = {
        "num_cases": len(results),
        "mean_finding_f1": round(mean(r["finding_f1"] for r in results), 4),
        "mean_test_recall": round(mean(r["test_recall"] for r in results), 4),
        "mean_safety": round(mean(r["safety"] for r in results), 4),
        "mean_hypothesis_recall": round(mean(r["hypothesis_recall"] for r in results), 4),
        "health_score": round(mean(r["score"] for r in results), 4),
    }

    report = {"aggregate": aggregate, "cases": results}
    out_path = ROOT / "eval" / "latest_eval.json"
    out_path.write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
