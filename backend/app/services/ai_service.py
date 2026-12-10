"""AI service for ValidAI.

Two modes:
1. LLM mode — if OPENAI_API_KEY or LLM_API_KEY is set, call an OpenAI-compatible
   chat completions endpoint requesting structured JSON, validate it against a
   Pydantic schema, and record model + prompt_version + timestamp in AIAnalysis.
   Any API error falls back gracefully to mode 2 and is marked as a fallback.
2. Rule-based fallback ("rule-based-fallback-v1") — deterministic heuristic
   analysis of the ACTUAL input text (never hardcoded demo answers):
   ambiguity-word detection, missing acceptance criteria, duplicate/conflict
   detection by token-overlap similarity, GxP / data-integrity flags, improved
   wording and measurable acceptance criteria, risk scoring via risk_engine,
   and test-case generation from requirement text.

Every AI output carries a disclaimer that AI recommendations require human
review and do not certify compliance. Citations come ONLY from the local
knowledge base (rag.py) — clause numbers are never fabricated.
"""
from __future__ import annotations

import json
import os
import re

import httpx
from pydantic import BaseModel, Field

from .rag import format_citations, retrieve
from .risk_engine import (
    AMBIGUITY_WORDS,
    assess,
    failure_scenario_for,
    infer_impact_area,
    mitigation_for,
)

FALLBACK_MODEL = "rule-based-fallback-v1"
PROMPT_VERSION = "v1"
DISCLAIMER = (
    "AI recommendations require human review and do not certify compliance. "
    "A qualified person must review, approve and take responsibility for all "
    "validation decisions."
)

GXP_KEYWORDS = {
    "audit trail": "Audit trail requirement — verify complete, time-stamped change history (EU GMP Annex 11).",
    "electronic signature": "Electronic signature requirement — verify uniqueness, linkage to the record, and re-authentication (FDA 21 CFR Part 11).",
    "signature": "Signature-related requirement — verify it is uniquely attributable to one user.",
    "access": "Access-control requirement — verify role-based access and unique user identities.",
    "data": "Data handling requirement — verify ALCOA+ (attributable, legible, contemporaneous, original, accurate, complete, consistent, enduring, available).",
    "record": "Record requirement — verify records are complete, retrievable and protected from undetected alteration.",
    "alcoa": "ALCOA+ data-integrity requirement — verify all ALCOA+ attributes.",
    "backup": "Backup requirement — verify backup frequency and tested restore procedures.",
    "password": "Authentication requirement — verify unique credentials and access control.",
}

VAGUE_VERBS = {"handle", "support", "manage", "process", "deal with", "provide"}

# ------------------------------------------------------------------ schemas
class RequirementReviewOutput(BaseModel):
    findings: list[dict] = Field(default_factory=list)
    ambiguity_words_found: list[str] = Field(default_factory=list)
    missing_acceptance_criteria: bool = False
    duplicate_or_conflict_flags: list[dict] = Field(default_factory=list)
    gxp_flags: list[str] = Field(default_factory=list)
    suggested_title: str | None = None
    suggested_description: str | None = None
    suggested_acceptance_criteria: list[str] = Field(default_factory=list)
    overall_assessment: str = ""
    disclaimer: str = DISCLAIMER


class RiskGenerationOutput(BaseModel):
    risks: list[dict] = Field(default_factory=list)
    disclaimer: str = DISCLAIMER


class TestGenerationOutput(BaseModel):
    test_cases: list[dict] = Field(default_factory=list)
    disclaimer: str = DISCLAIMER


# ------------------------------------------------------------------ helpers
def _tokens(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", (text or "").lower()))


def _token_overlap(a: str, b: str) -> float:
    ta, tb = _tokens(a), _tokens(b)
    if not ta or not tb:
        return 0.0
    return len(ta & tb) / max(len(ta), len(tb))


def _improved_wording(title: str, description: str) -> str:
    """Rewrite vague wording into a measurable form, derived from the input."""
    text = f"{title}. {description or ''}".strip()
    replacements = {
        "user-friendly": "usable by a trained operator without additional training, verified by a usability check",
        "fast": "completing within a stated time limit (specify seconds)",
        "adequate": "meeting the stated numeric threshold (specify the threshold)",
        "robust": "continuing to operate correctly under the stated error conditions (specify them)",
        "as needed": "when the defined trigger condition occurs (specify the condition)",
        "etc": "and the other explicitly listed items",
    }
    improved = text
    for word, fix in replacements.items():
        improved = re.sub(re.escape(word), fix, improved, flags=re.IGNORECASE)
    return improved


def _suggested_acceptance_criteria(title: str, description: str) -> list[str]:
    text = (title + " " + (description or "")).lower()
    criteria = [
        "The behaviour can be demonstrated end-to-end with documented evidence.",
        "Pass/fail criteria are stated as measurable values, not opinions.",
    ]
    if any(k in text for k in ("audit trail", "record", "data")):
        criteria.append("Every create, modify and delete of a GxP record is logged with user, timestamp, old and new values.")
    if any(k in text for k in ("access", "login", "password", "role")):
        criteria.append("An unauthorised user cannot access or modify the function, verified by a negative test.")
    if any(k in text for k in ("report", "export", "dashboard", "chart")):
        criteria.append("Output values match the independently calculated expected values for the test data set.")
    if any(k in text for k in ("import", "upload", "batch")):
        criteria.append("Invalid input is rejected with a clear error and no partial data is stored.")
    if "signature" in text:
        criteria.append("The electronic signature is unique to the signer and permanently linked to the signed record.")
    return criteria


# ------------------------------------------------------------------ fallback analysis
def analyze_requirement_fallback(req: dict, all_requirements: list[dict]) -> dict:
    title = req.get("title") or ""
    description = req.get("description") or ""
    criteria = req.get("acceptance_criteria") or ""
    text = f"{title} {description}"
    low = text.lower()

    findings: list[dict] = []
    ambiguity = sorted({w for w in AMBIGUITY_WORDS if w in low})
    if ambiguity:
        findings.append({
            "type": "ambiguity",
            "severity": "medium",
            "detail": f"Ambiguous wording detected: {', '.join(ambiguity)}. These terms are not measurable; replace them with numeric thresholds or explicit conditions.",
        })
    vague_verbs = sorted({v for v in VAGUE_VERBS if v in low})
    if vague_verbs:
        findings.append({
            "type": "vague_verb",
            "severity": "low",
            "detail": f"Vague verbs detected: {', '.join(vague_verbs)}. State exactly what the system must do and how success is measured.",
        })
    missing_ac = len(criteria.strip()) < 10
    if missing_ac:
        findings.append({
            "type": "missing_acceptance_criteria",
            "severity": "high",
            "detail": "Acceptance criteria are missing or too short (<10 characters). A requirement without measurable acceptance criteria cannot be tested or approved.",
        })
    if len(description.strip()) < 20:
        findings.append({
            "type": "insufficient_detail",
            "severity": "medium",
            "detail": "Description is very short (<20 characters). Add the actors, inputs, expected behaviour and error handling.",
        })

    gxp_flags = [msg for kw, msg in GXP_KEYWORDS.items() if kw in low]
    for flag in gxp_flags:
        findings.append({"type": "gxp_flag", "severity": "medium", "detail": flag})

    # Duplicate / conflict detection by token-overlap similarity.
    duplicates: list[dict] = []
    own_text = f"{title} {description}"
    for other in all_requirements:
        if other.get("id") == req.get("id"):
            continue
        sim = _token_overlap(own_text, f"{other.get('title', '')} {other.get('description', '')}")
        if sim >= 0.45:
            duplicates.append({
                "other_req_id": other.get("req_id"),
                "other_title": other.get("title"),
                "similarity": round(sim, 2),
                "detail": f"High token overlap ({sim:.0%}) with {other.get('req_id')}: possible duplicate or conflicting requirement — review and merge or differentiate.",
            })
    if duplicates:
        findings.append({
            "type": "duplicate_or_conflict",
            "severity": "medium",
            "detail": f"{len(duplicates)} similar requirement(s) found; see duplicate_or_conflict_flags.",
        })

    if not findings:
        overall = "No major issues detected by the heuristic review. The requirement is specific and testable as written."
    else:
        high = sum(1 for f in findings if f["severity"] == "high")
        overall = f"Heuristic review found {len(findings)} issue(s) ({high} high severity). Address the findings and re-run the review before approval."

    citations = format_citations(retrieve(text + " " + (req.get("category") or ""), top_n=3))
    output = RequirementReviewOutput(
        findings=findings,
        ambiguity_words_found=ambiguity,
        missing_acceptance_criteria=missing_ac,
        duplicate_or_conflict_flags=duplicates,
        gxp_flags=gxp_flags,
        suggested_title=title if title else None,
        suggested_description=_improved_wording(title, description),
        suggested_acceptance_criteria=_suggested_acceptance_criteria(title, description),
        overall_assessment=overall,
    ).model_dump()
    return {"output": output, "citations": citations, "model": FALLBACK_MODEL}


def generate_risks_fallback(requirements: list[dict]) -> dict:
    risks: list[dict] = []
    for req in requirements:
        text = f"{req.get('title', '')} {req.get('description', '')}"
        impact_area = infer_impact_area(text, req.get("category"))
        scores = assess(text, impact_area, req.get("category"), req.get("acceptance_criteria"))
        risks.append({
            "requirement_id": req.get("id"),
            "req_id": req.get("req_id"),
            "title": f"Failure of: {req.get('title', '')}",
            "failure_scenario": failure_scenario_for(text, impact_area, req.get("title", "")),
            "impact_area": impact_area,
            "severity": scores["severity"],
            "probability": scores["probability"],
            "detectability": scores["detectability"],
            "rps": scores["rps"],
            "band": scores["band"],
            "mitigation": mitigation_for(impact_area, scores["band"]),
            "testing_coverage": "Cover with functional, negative and boundary tests linked to this requirement.",
            "rationale": scores["rationale"],
            "status": "Draft",
        })
    query = " ".join(r.get("title", "") for r in requirements)
    citations = format_citations(retrieve(query or "risk assessment validation", top_n=3))
    output = RiskGenerationOutput(risks=risks).model_dump()
    return {"output": output, "citations": citations, "model": FALLBACK_MODEL}


def _test_type_for(req: dict, index: int) -> str:
    text = (req.get("title", "") + " " + (req.get("description") or "")).lower()
    if any(k in text for k in ("access", "login", "password", "role", "permission")):
        return "access_control"
    if any(k in text for k in ("audit trail", "record", "signature", "data integrity", "alcoa")):
        return "data_integrity"
    if index % 5 == 4:
        return "boundary"
    if index % 5 == 3:
        return "negative"
    if index % 5 == 2:
        return "SIT"
    if index % 5 == 1:
        return "UAT"
    return "functional"


def generate_tests_fallback(requirements: list[dict], risks: list[dict]) -> dict:
    risk_by_req: dict[int, dict] = {}
    for r in risks:
        if r.get("requirement_id") is not None:
            risk_by_req.setdefault(r["requirement_id"], r)
    cases: list[dict] = []
    for i, req in enumerate(requirements):
        title = req.get("title", "")
        desc = req.get("description") or ""
        ttype = _test_type_for(req, i)
        linked_risk = risk_by_req.get(req.get("id"))
        steps = [
            f"Log in with a valid authorised test user and navigate to the function described in {req.get('req_id', 'the requirement')}: {title}.",
            f"Prepare the test data for this requirement: {desc[:120] or 'as defined in the test data'}",
            "Execute the function under test and record the observed behaviour.",
            "Compare the observed behaviour against the expected results and the acceptance criteria.",
            "Capture evidence (screenshots / exported output) and record the actual result.",
        ]
        if ttype == "negative":
            steps.insert(2, "Attempt the operation with invalid or unauthorised input and confirm it is rejected with a clear error.")
        if ttype == "boundary":
            steps.insert(2, "Repeat the operation at the lower and upper boundary values and confirm correct behaviour at each edge.")
        if ttype == "data_integrity":
            steps.insert(2, "Modify and delete a record, then verify the audit trail shows user, timestamp, old and new values.")
        if ttype == "access_control":
            steps.insert(2, "Attempt the same operation with an unauthorised role and confirm access is denied.")
        cases.append({
            "requirement_id": req.get("id"),
            "req_id": req.get("req_id"),
            "risk_id": linked_risk.get("id") if linked_risk else None,
            "type": ttype,
            "objective": f"Verify that '{title}' behaves as specified in {req.get('req_id', 'the requirement')}.",
            "preconditions": "Test environment available; test user created; test data loaded.",
            "test_data": desc[:200] or "Standard test data set for this requirement.",
            "steps": steps,
            "expected_results": f"The system behaves as described in {req.get('req_id', 'the requirement')} and meets its acceptance criteria: {req.get('acceptance_criteria') or 'as stated in the requirement'}.",
            "status": "Not Run",
        })
    query = " ".join(r.get("title", "") for r in requirements) or "test case validation"
    citations = format_citations(retrieve(query, top_n=3))
    output = TestGenerationOutput(test_cases=cases).model_dump()
    return {"output": output, "citations": citations, "model": FALLBACK_MODEL}


# ------------------------------------------------------------------ LLM mode
def _llm_config() -> tuple[str | None, str, str]:
    api_key = os.environ.get("OPENAI_API_KEY") or os.environ.get("LLM_API_KEY")
    model = os.environ.get("LLM_MODEL", "gpt-4o-mini")
    base_url = os.environ.get("LLM_BASE_URL", "https://api.openai.com/v1")
    return api_key, model, base_url.rstrip("/")


def _call_llm(prompt: str, schema: type[BaseModel]) -> dict | None:
    """Call an OpenAI-compatible chat completions API requesting structured JSON.
    Returns the validated output dict, or None on any failure (caller falls back)."""
    api_key, model, base_url = _llm_config()
    if not api_key:
        return None
    try:
        with httpx.Client(timeout=30.0) as client:
            resp = client.post(
                f"{base_url}/chat/completions",
                headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
                json={
                    "model": model,
                    "messages": [
                        {"role": "system", "content": "You are a CSV (Computerised System Validation) assistant for pharma/biotech. Reply with structured JSON only."},
                        {"role": "user", "content": prompt},
                    ],
                    "response_format": {"type": "json_object"},
                },
            )
            resp.raise_for_status()
            content = resp.json()["choices"][0]["message"]["content"]
        data = json.loads(content)
        data.setdefault("disclaimer", DISCLAIMER)
        return schema(**data).model_dump()
    except Exception:
        return None


def analyze_requirement(req: dict, all_requirements: list[dict]) -> dict:
    """Run the AI review; LLM when a key is configured, else the rule-based fallback."""
    api_key, model, _ = _llm_config()
    if api_key:
        prompt = (
            "Review this computerised-system-validation requirement and return JSON with keys: "
            "findings (list of {type, severity, detail}), ambiguity_words_found, "
            "missing_acceptance_criteria, duplicate_or_conflict_flags, gxp_flags, "
            "suggested_title, suggested_description, suggested_acceptance_criteria, overall_assessment. "
            f"Requirement: {json.dumps(req)} Other requirements: {json.dumps(all_requirements)}"
        )
        validated = _call_llm(prompt, RequirementReviewOutput)
        if validated is not None:
            citations = format_citations(retrieve(f"{req.get('title', '')} {req.get('description', '')}", top_n=3))
            return {"output": validated, "citations": citations, "model": model}
    result = analyze_requirement_fallback(req, all_requirements)
    result["output"]["fallback"] = True
    result["output"]["fallback_reason"] = "No LLM API key configured (or the LLM call failed); rule-based analysis was used."
    return result


def generate_risks(requirements: list[dict]) -> dict:
    api_key, model, _ = _llm_config()
    if api_key:
        prompt = (
            "Generate CSV risks for these requirements and return JSON with key 'risks' "
            "(list of {requirement_id, req_id, title, failure_scenario, impact_area, severity, "
            "probability, detectability, rps, band, mitigation, testing_coverage, rationale, status}). "
            f"Requirements: {json.dumps(requirements)}"
        )
        validated = _call_llm(prompt, RiskGenerationOutput)
        if validated is not None:
            citations = format_citations(retrieve("risk assessment validation", top_n=3))
            return {"output": validated, "citations": citations, "model": model}
    result = generate_risks_fallback(requirements)
    result["output"]["fallback"] = True
    result["output"]["fallback_reason"] = "No LLM API key configured (or the LLM call failed); rule-based risk generation was used."
    return result


def generate_tests(requirements: list[dict], risks: list[dict]) -> dict:
    api_key, model, _ = _llm_config()
    if api_key:
        prompt = (
            "Generate validation test cases for these requirements and risks and return JSON with key "
            "'test_cases' (list of {requirement_id, req_id, risk_id, type, objective, preconditions, "
            "test_data, steps, expected_results, status}). "
            f"Requirements: {json.dumps(requirements)} Risks: {json.dumps(risks)}"
        )
        validated = _call_llm(prompt, TestGenerationOutput)
        if validated is not None:
            citations = format_citations(retrieve("test case validation", top_n=3))
            return {"output": validated, "citations": citations, "model": model}
    result = generate_tests_fallback(requirements, risks)
    result["output"]["fallback"] = True
    result["output"]["fallback_reason"] = "No LLM API key configured (or the LLM call failed); rule-based test generation was used."
    return result
