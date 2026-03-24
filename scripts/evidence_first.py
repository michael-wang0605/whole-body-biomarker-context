#!/usr/bin/env python3
"""Evidence-first hypothesis generation.

Flow:
1) Extract abnormal findings only
2) Search papers in parallel for each finding/system
3) Synthesize evidence-backed hypothesis candidates
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from collections import defaultdict
from typing import Dict, List

from engine import analyze
from evidence import _arxiv_search


def _finding_queries(findings: List[Dict]) -> Dict[str, str]:
    q = {}
    for f in findings:
        marker = f["marker"]
        status = f["status"]
        key = f"{marker}:{status}"
        q[key] = (
            f"{marker} {status} biomarker mechanism differential diagnosis confounders systematic review"
        )
    return q


def search_evidence_parallel(findings: List[Dict], per_finding: int = 4, workers: int = 8) -> Dict[str, List[Dict]]:
    queries = _finding_queries(findings)
    out: Dict[str, List[Dict]] = {}

    with ThreadPoolExecutor(max_workers=max(1, workers)) as ex:
        futs = {
            ex.submit(_arxiv_search, query, per_finding): key
            for key, query in queries.items()
        }
        for fut in as_completed(futs):
            key = futs[fut]
            try:
                out[key] = fut.result()
            except Exception as e:
                out[key] = [{"title": f"search failed: {str(e)[:160]}", "url": "", "source": "arxiv-api"}]
    return out


def synthesize_hypotheses_from_evidence(analysis: Dict, evidence_map: Dict[str, List[Dict]]) -> List[Dict]:
    # Keep the original deterministic hypotheses, but enrich confidence with evidence density.
    base = analysis.get("hypotheses", [])
    findings = analysis.get("key_findings", [])

    # map marker -> evidence count
    ev_count = defaultdict(int)
    for k, refs in evidence_map.items():
        marker = k.split(":", 1)[0]
        ev_count[marker] += len([r for r in refs if r.get("url") or r.get("title")])

    out = []
    for h in base:
        support_markers = [s.split(":", 1)[0] for s in h.get("supporting_observations", [])]
        density = sum(ev_count.get(m, 0) for m in support_markers)

        confidence = h.get("confidence", "low")
        if density >= 10 and confidence == "medium":
            confidence = "high"
        elif density <= 2 and confidence == "high":
            confidence = "medium"

        out.append(
            {
                **h,
                "evidence_density": density,
                "confidence": confidence,
            }
        )

    # If no base hypotheses, create exploratory candidates from repeated abnormal domains
    if not out and findings:
        domain_counts = defaultdict(int)
        for f in findings:
            m = f["marker"]
            if m in {"fasting_insulin", "hba1c", "triglycerides", "hdl_c"}:
                domain_counts["Metabolic dysregulation candidate"] += 1
            if m in {"ldl_c", "apob", "non_hdl_c", "lp_a"}:
                domain_counts["Atherogenic risk candidate"] += 1
            if m in {"hemoglobin", "ferritin", "transferrin_saturation"}:
                domain_counts["Hematology/iron candidate"] += 1
            if m in {"tsh", "free_t4", "free_t3"}:
                domain_counts["Thyroid-axis candidate"] += 1

        for name, cnt in sorted(domain_counts.items(), key=lambda x: x[1], reverse=True):
            conf = "low" if cnt == 1 else "medium"
            out.append(
                {
                    "name": name,
                    "confidence": conf,
                    "support_count": cnt,
                    "supporting_observations": [],
                    "missing_key_markers": [],
                    "evidence_density": 0,
                }
            )

    return out


def evidence_first_analyze(payload: Dict, per_finding: int = 4, workers: int = 8) -> Dict:
    analysis = analyze(payload)
    findings = analysis.get("key_findings", [])
    ev_map = search_evidence_parallel(findings, per_finding=per_finding, workers=workers)
    hypotheses = synthesize_hypotheses_from_evidence(analysis, ev_map)

    return {
        **analysis,
        "evidence_first": {
            "mode": "evidence-first",
            "parallel_workers": workers,
            "papers_per_finding": per_finding,
            "finding_evidence": ev_map,
        },
        "hypotheses": hypotheses,
    }
