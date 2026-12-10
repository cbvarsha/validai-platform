"""Heuristic risk engine (rule-based, documented rules, no LLM needed).

RPS = severity * probability * detectability (each 1-5, so RPS is 1-125).

Scoring rules (documented, deterministic):
- Severity is driven by impact_area and by patient-safety / quality keywords
  in the requirement text:
    * impact_area == "patient_safety" -> base 5
    * impact_area == "data_integrity"  -> base 4
    * impact_area == "product_quality" -> base 3
    * keywords "patient", "safety", "harm", "adverse", "dose" -> at least 5
    * keywords "audit trail", "signature", "record", "data integrity" -> at least 4
    * keywords "cosmetic", "display", "colour", "label" (display-only) -> at most 2
- Probability is driven by requirement complexity / ambiguity:
    * ambiguous wording present (see ai_service.AMBIGUITY_WORDS) -> +1
    * long/complex description (> 300 chars) -> +1
    * category in ("integration", "data_migration", "interface") -> +1
    * otherwise base 2; clamped to 1-5.
- Detectability is driven by how observable a failure would be:
    * failure would be silent (keywords: "silent", "undetected", "background",
      "batch", "calculation") or no audit trail mentioned -> 4
    * visible UI failure / explicit acceptance criteria -> 2
    * otherwise base 3; clamped to 1-5.

RPS bands: Low 1-20, Medium 21-60, High 61-125.
"""
from __future__ import annotations

import re

AMBIGUITY_WORDS = {
    "user-friendly", "fast", "adequate", "as needed", "etc", "robust",
    "appropriate", "sufficient", "reasonable", "intuitive", "seamless",
    "efficient", "timely", "easy", "simple", "flexible", "optimal",
}

PATIENT_KEYWORDS = {"patient", "safety", "harm", "adverse", "dose", "dosage", "clinical", "sterile"}
DATA_KEYWORDS = {"audit trail", "electronic signature", "signature", "record", "data integrity", "alcoa", "tamper"}
DISPLAY_KEYWORDS = {"cosmetic", "display", "colour", "color", "label", "layout"}
SILENT_KEYWORDS = {"silent", "undetected", "background", "batch", "calculation", "import", "export", "migration"}
COMPLEX_CATEGORIES = {"integration", "data_migration", "interface", "data import", "calculation"}


def _contains(text: str, keywords) -> bool:
    low = (text or "").lower()
    return any(k in low for k in keywords)


def score_severity(text: str, impact_area: str) -> tuple[int, str]:
    base = {"patient_safety": 5, "data_integrity": 4, "product_quality": 3}.get(impact_area, 3)
    reasons = [f"base severity {base} for impact_area '{impact_area}'"]
    if _contains(text, PATIENT_KEYWORDS):
        base = max(base, 5)
        reasons.append("patient-safety keywords present -> severity at least 5")
    elif _contains(text, DATA_KEYWORDS):
        base = max(base, 4)
        reasons.append("data-integrity keywords present -> severity at least 4")
    if _contains(text, DISPLAY_KEYWORDS) and not _contains(text, PATIENT_KEYWORDS | DATA_KEYWORDS):
        base = min(base, 2)
        reasons.append("display-only wording -> severity capped at 2")
    return max(1, min(5, base)), "; ".join(reasons)


def score_probability(text: str, category: str | None) -> tuple[int, str]:
    score, reasons = 2, ["base probability 2"]
    low = (text or "").lower()
    ambiguous = [w for w in AMBIGUITY_WORDS if w in low]
    if ambiguous:
        score += 1
        reasons.append(f"ambiguous wording ({', '.join(sorted(ambiguous))}) -> +1")
    if len(text or "") > 300:
        score += 1
        reasons.append("long/complex description (>300 chars) -> +1")
    if (category or "").lower() in COMPLEX_CATEGORIES:
        score += 1
        reasons.append(f"complex category '{category}' -> +1")
    return max(1, min(5, score)), "; ".join(reasons)


def score_detectability(text: str, acceptance_criteria: str | None) -> tuple[int, str]:
    if acceptance_criteria and len(acceptance_criteria) >= 10:
        score, reasons = 2, ["measurable acceptance criteria present -> detectability 2"]
    else:
        score, reasons = 3, ["no measurable acceptance criteria -> detectability 3"]
    if _contains(text, SILENT_KEYWORDS):
        score = max(score, 4)
        reasons.append("failure could be silent (batch/calculation/import) -> detectability at least 4")
    if "audit trail" in (text or "").lower():
        score = min(score, 3)
        reasons.append("audit trail mentioned -> detectability capped at 3")
    return max(1, min(5, score)), "; ".join(reasons)


def rps_band(rps: int) -> str:
    if rps <= 20:
        return "Low"
    if rps <= 60:
        return "Medium"
    return "High"


def assess(text: str, impact_area: str, category: str | None = None, acceptance_criteria: str | None = None) -> dict:
    severity, sev_r = score_severity(text, impact_area)
    probability, prob_r = score_probability(text, category)
    detectability, det_r = score_detectability(text, acceptance_criteria)
    rps = severity * probability * detectability
    return {
        "severity": severity,
        "probability": probability,
        "detectability": detectability,
        "rps": rps,
        "band": rps_band(rps),
        "rationale": f"Severity: {sev_r}. Probability: {prob_r}. Detectability: {det_r}. RPS = {severity} x {probability} x {detectability} = {rps} ({rps_band(rps)}).",
    }


def infer_impact_area(text: str, category: str | None = None) -> str:
    low = ((text or "") + " " + (category or "")).lower()
    if _contains(low, PATIENT_KEYWORDS):
        return "patient_safety"
    if _contains(low, DATA_KEYWORDS):
        return "data_integrity"
    return "product_quality"


def failure_scenario_for(text: str, impact_area: str, title: str) -> str:
    if impact_area == "patient_safety":
        return f"Failure of '{title}': incorrect or unsafe output reaches a patient-facing decision, causing harm or a wrong treatment/batch disposition."
    if impact_area == "data_integrity":
        return f"Failure of '{title}': a GxP record is altered, deleted or created without a complete audit trail, breaking ALCOA+ and making the record untrustworthy."
    return f"Failure of '{title}': the function does not behave as specified, so a defective batch or incorrect quality result is released or reported."


def mitigation_for(impact_area: str, band: str) -> str:
    base = {
        "patient_safety": "Add independent verification of the output, boundary and negative testing, and QA review before release.",
        "data_integrity": "Enforce audit-trail logging, unique user attribution, access control, and periodic audit-trail review.",
        "product_quality": "Add functional and regression testing with documented expected results and evidence capture.",
    }[impact_area]
    if band == "High":
        base += " Treat as high priority: additional independent review and extended test coverage are required."
    return base
