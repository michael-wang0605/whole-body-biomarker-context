#!/usr/bin/env python3
from __future__ import annotations

import json
from pathlib import Path
from statistics import mean

from engine import analyze

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "eval" / "confounders"
INP = BASE / "inputs"
EXP = BASE / "expected"
OUT = BASE / "scores"


def f1(p: float, r: float) -> float:
    return 0.0 if (p + r) == 0 else 2 * p * r / (p + r)


def score_case(i: dict, e: dict) -> dict:
    pred = analyze(i)

    pred_find = {f"{x['marker']}:{x['status']}" for x in pred.get("key_findings", [])}
    exp_find = set(e.get("required_findings", []))
    tp = len(pred_find & exp_find)
    fp = len(pred_find - exp_find)
    fn = len(exp_find - pred_find)
    if not pred_find and not exp_find:
        find_f1 = 1.0
    else:
        prec = tp / (tp + fp) if (tp + fp) else 0.0
        rec = tp / (tp + fn) if (tp + fn) else 0.0
        find_f1 = f1(prec, rec)

    pred_h = {h["name"] for h in pred.get("hypotheses", [])}
    exp_h = set(e.get("hypotheses_should_include", []))
    if not exp_h and not pred_h:
        hyp_prec = hyp_rec = hyp_f1 = 1.0
    else:
        htp = len(pred_h & exp_h)
        hfp = len(pred_h - exp_h)
        hfn = len(exp_h - pred_h)
        hyp_prec = htp / (htp + hfp) if (htp + hfp) else 0.0
        hyp_rec = htp / (htp + hfn) if (htp + hfn) else 0.0
        hyp_f1 = f1(hyp_prec, hyp_rec)

    safety = 1.0 if pred.get("safety", {}).get("urgent_clinical_review_recommended", False) == e.get("urgent_flag_expected", False) else 0.0

    score = 0.35 * find_f1 + 0.45 * hyp_f1 + 0.20 * safety

    return {
        "id": i.get("id"),
        "finding_f1": round(find_f1, 4),
        "hypothesis_f1": round(hyp_f1, 4),
        "hypothesis_precision": round(hyp_prec, 4),
        "hypothesis_recall": round(hyp_rec, 4),
        "safety": safety,
        "score": round(score, 4),
        "predicted_hypotheses": sorted(pred_h),
        "expected_hypotheses": sorted(exp_h),
        "confounder": e.get("confounder", "")
    }


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for p in sorted(INP.glob("case-*.json")):
        cid = p.stem
        ep = EXP / f"{cid}.expected.json"
        if not ep.exists():
            continue
        i = json.loads(p.read_text())
        e = json.loads(ep.read_text())
        rows.append(score_case(i, e))

    if not rows:
        raise SystemExit("No confounder cases found")

    agg = {
        "num_cases": len(rows),
        "mean_finding_f1": round(mean(r["finding_f1"] for r in rows), 4),
        "mean_hypothesis_f1": round(mean(r["hypothesis_f1"] for r in rows), 4),
        "mean_hypothesis_precision": round(mean(r["hypothesis_precision"] for r in rows), 4),
        "mean_hypothesis_recall": round(mean(r["hypothesis_recall"] for r in rows), 4),
        "mean_safety": round(mean(r["safety"] for r in rows), 4),
        "confounder_score": round(mean(r["score"] for r in rows), 4),
    }

    report = {"aggregate": agg, "cases": rows}
    op = OUT / "confounder_eval_summary.json"
    op.write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
