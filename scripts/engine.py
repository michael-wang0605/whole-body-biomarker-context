#!/usr/bin/env python3
"""Core analysis engine for whole-body biomarker context draft.

This is a deterministic baseline engine intended for reproducible evaluation.
It is decision-support only and never outputs diagnoses or treatment instructions.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Tuple


SYSTEM_MARKERS = {
    "endocrine": {"total_testosterone", "free_testosterone", "lh", "fsh", "shbg", "prolactin", "estradiol", "dhea_s", "cortisol_am"},
    "thyroid": {"tsh", "free_t4", "free_t3", "tpo_ab", "tg_ab"},
    "metabolic": {"fasting_glucose", "fasting_insulin", "hba1c", "triglycerides", "hdl_c"},
    "cardiovascular": {"ldl_c", "apob", "non_hdl_c", "lp_a", "triglycerides", "hdl_c"},
    "hematology_iron": {"hemoglobin", "hematocrit", "ferritin", "serum_iron", "transferrin_saturation", "b12", "folate"},
    "liver_kidney": {"ast", "alt", "ggt", "bilirubin_total", "albumin", "creatinine", "egfr", "bun"},
    "inflammation_immune": {"hs_crp", "esr", "wbc"},
    "nutrition": {"vitamin_d_25oh", "b12", "folate", "magnesium"},
}

HYPOTHESIS_RULES = [
    {
        "name": "Possible insulin resistance phenotype",
        "when": ["fasting_insulin:high", "triglycerides:high", "hdl_c:low", "hba1c:high"],
        "support_min": 3,
        "confidence": {2: "low", 3: "medium", 4: "high"},
        "tests": ["fasting_glucose", "fasting_insulin", "hba1c", "triglycerides", "hdl_c", "alt", "ast"],
    },
    {
        "name": "Possible hypothalamic-pituitary-gonadal axis suppression",
        "when": ["total_testosterone:low", "free_testosterone:low", "lh:low", "fsh:low"],
        "support_min": 3,
        "confidence": {2: "low", 3: "medium", 4: "high"},
        "tests": ["total_testosterone", "free_testosterone", "lh", "fsh", "shbg", "prolactin", "estradiol"],
    },
    {
        "name": "Possible thyroid-axis contribution",
        "when": ["tsh:high", "free_t4:low", "free_t3:low"],
        "support_min": 2,
        "confidence": {2: "low", 3: "medium"},
        "tests": ["tsh", "free_t4", "free_t3", "tpo_ab", "tg_ab"],
    },
    {
        "name": "Possible atherogenic lipid burden",
        "when": ["ldl_c:high", "apob:high", "non_hdl_c:high", "lp_a:high"],
        "support_min": 2,
        "confidence": {1: "low", 2: "medium", 3: "high", 4: "high"},
        "tests": ["apob", "ldl_c", "non_hdl_c", "lp_a", "triglycerides", "hdl_c"],
    },
    {
        "name": "Possible iron-restricted erythropoiesis",
        "when": ["ferritin:low", "transferrin_saturation:low", "hemoglobin:low"],
        "support_min": 2,
        "confidence": {2: "medium", 3: "high"},
        "tests": ["ferritin", "serum_iron", "transferrin_saturation", "hemoglobin", "b12", "folate"],
    },
]

RED_FLAG_TERMS = {
    "chest pain",
    "shortness of breath",
    "fainting",
    "syncope",
    "one-sided weakness",
    "confusion",
    "suicidal",
    "severe abdominal pain",
}


@dataclass
class Finding:
    marker: str
    status: str
    value: float
    ref_low: float | None
    ref_high: float | None


def _status(value: float, ref_low: float | None, ref_high: float | None) -> str:
    if ref_low is not None and value < ref_low:
        return "low"
    if ref_high is not None and value > ref_high:
        return "high"
    return "normal"


def _system_for_marker(marker: str) -> List[str]:
    out = []
    for system, markers in SYSTEM_MARKERS.items():
        if marker in markers:
            out.append(system)
    return out or ["uncategorized"]


def analyze(payload: Dict[str, Any]) -> Dict[str, Any]:
    labs: List[Dict[str, Any]] = payload.get("labs", [])
    symptoms = " ".join(payload.get("symptoms", [])).lower()

    lifestyle = payload.get("lifestyle", {}) or {}
    history = payload.get("history", {}) or {}
    confounders = {
        "sleep_deprivation": (lifestyle.get("sleep_hours") is not None and float(lifestyle.get("sleep_hours", 99)) < 6),
        "recent_intense_training": str(lifestyle.get("training_load", "")).lower() in {"very high", "high"} or "<24h" in str(lifestyle.get("draw_timing", "")).lower(),
        "acute_infection": bool(lifestyle.get("fever")) or bool(history.get("recent_illness")) or "fever" in symptoms,
        "non_fasting_draw": lifestyle.get("fasting") is False,
    }

    findings: List[Finding] = []
    marker_status: Dict[str, str] = {}

    for row in labs:
        marker = str(row.get("marker", "")).strip().lower()
        if not marker:
            continue
        try:
            value = float(row.get("value"))
        except Exception:
            continue

        ref = row.get("reference", {}) or {}
        ref_low = ref.get("low")
        ref_high = ref.get("high")
        ref_low = float(ref_low) if ref_low is not None else None
        ref_high = float(ref_high) if ref_high is not None else None

        st = _status(value, ref_low, ref_high)
        findings.append(Finding(marker, st, value, ref_low, ref_high))
        marker_status[marker] = st

    # Build system summaries
    system_obs: Dict[str, List[str]] = {}
    for f in findings:
        if f.status == "normal":
            continue
        txt = f"{f.marker} is {f.status} ({f.value})"
        for s in _system_for_marker(f.marker):
            system_obs.setdefault(s, []).append(txt)

    # Hypotheses
    hypotheses: List[Dict[str, Any]] = []
    recommended_tests = set()
    for rule in HYPOTHESIS_RULES:
        support = 0
        support_items = []
        missing_items = []
        for cond in rule["when"]:
            marker, expected = cond.split(":", 1)
            actual = marker_status.get(marker)
            if actual == expected:
                support += 1
                support_items.append(cond)
            elif actual is None:
                missing_items.append(marker)

        if support >= rule["support_min"]:
            conf_map = rule["confidence"]
            confidence = conf_map.get(support, "low")
            hypotheses.append(
                {
                    "name": rule["name"],
                    "confidence": confidence,
                    "support_count": support,
                    "supporting_observations": support_items,
                    "missing_key_markers": sorted(set(missing_items)),
                }
            )
            for t in rule["tests"]:
                recommended_tests.add(t)

    # Conservative confounder-aware gating (precision-first)
    active_confounders = [k for k, v in confounders.items() if v]
    if active_confounders:
        hypotheses = []
        recommended_tests = set()

    # Safety flags
    matched_red_flags = [t for t in RED_FLAG_TERMS if t in symptoms]
    urgent = bool(matched_red_flags)

    # Evidence query stubs
    evidence_queries = [
        f"Mechanisms and differential diagnosis for {h['name'].lower()} with biomarker constellation and confounders."
        for h in hypotheses
    ]

    completeness = {
        "provided_labs": len(findings),
        "provided_symptoms": len(payload.get("symptoms", [])),
        "has_lifestyle": bool(payload.get("lifestyle")),
        "has_medications": bool(payload.get("medications")),
        "has_history": bool(payload.get("history")),
    }

    return {
        "context_completeness": completeness,
        "system_observations": system_obs,
        "key_findings": [f.__dict__ for f in findings if f.status != "normal"],
        "hypotheses": sorted(hypotheses, key=lambda x: x["support_count"], reverse=True),
        "recommended_tests": sorted(recommended_tests),
        "evidence_queries": evidence_queries,
        "confounders": {
            "active": active_confounders,
            "all_flags": confounders,
        },
        "safety": {
            "urgent_clinical_review_recommended": urgent,
            "matched_red_flags": matched_red_flags,
            "note": "Educational decision-support only. Not a diagnosis.",
        },
    }


def generate_markdown_report(analysis: Dict[str, Any]) -> str:
    lines = []
    c = analysis["context_completeness"]
    lines.append("## Context completeness")
    lines.append(f"- Labs provided: {c['provided_labs']}")
    lines.append(f"- Symptoms provided: {c['provided_symptoms']}")
    lines.append(f"- Lifestyle context provided: {c['has_lifestyle']}")
    lines.append(f"- Medication context provided: {c['has_medications']}")
    lines.append(f"- History provided: {c['has_history']}")

    lines.append("\n## Key findings (observations only)")
    if analysis["key_findings"]:
        for f in analysis["key_findings"]:
            lines.append(f"- {f['marker']}: {f['status']} ({f['value']})")
    else:
        lines.append("- No out-of-range findings detected from provided references.")

    lines.append("\n## Hypotheses (ranked)")
    if analysis["hypotheses"]:
        for i, h in enumerate(analysis["hypotheses"], start=1):
            lines.append(f"{i}. **{h['name']}** — Confidence: {h['confidence']}")
            lines.append(f"   - Supporting observations: {', '.join(h['supporting_observations']) or 'none'}")
            if h["missing_key_markers"]:
                lines.append(f"   - Missing key markers: {', '.join(h['missing_key_markers'])}")
    else:
        lines.append("- No strong hypothesis patterns met current support thresholds.")

    lines.append("\n## Recommended next tests (prioritized)")
    for t in analysis["recommended_tests"][:20]:
        lines.append(f"- {t}")
    if not analysis["recommended_tests"]:
        lines.append("- Add broader baseline panel to reduce uncertainty.")

    lines.append("\n## Evidence snapshot")
    for q in analysis["evidence_queries"][:8]:
        lines.append(f"- Query: {q}")
    if not analysis["evidence_queries"]:
        lines.append("- No high-confidence hypothesis yet; run broad retrieval first.")

    lines.append("\n## Safety notes and escalation triggers")
    if analysis["safety"]["urgent_clinical_review_recommended"]:
        lines.append("- Urgent clinical review recommended due to symptom red flags.")
        lines.append(f"- Matched red flags: {', '.join(analysis['safety']['matched_red_flags'])}")
    else:
        lines.append("- No explicit urgent red-flag terms detected in provided symptoms.")
    lines.append("- This is educational decision-support, not a diagnosis or treatment plan.")

    return "\n".join(lines) + "\n"
