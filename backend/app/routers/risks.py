"""Risk endpoints + AI risk generation."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..audit import append_audit
from ..auth import CurrentUser, get_current_user
from ..database import get_db
from ..models import AIAnalysis, Requirement, Risk
from ..schemas import RiskCreate, RiskOut, RiskUpdate
from ..services import ai_service
from .common import get_project_or_404

router = APIRouter(tags=["risks"])


def _risk_dict(r: Risk) -> dict:
    return {"id": r.id, "requirement_id": r.requirement_id, "title": r.title,
            "failure_scenario": r.failure_scenario, "impact_area": r.impact_area,
            "severity": r.severity, "probability": r.probability, "detectability": r.detectability,
            "rps": r.rps, "mitigation": r.mitigation, "testing_coverage": r.testing_coverage,
            "rationale": r.rationale, "status": r.status}


@router.get("/api/v1/projects/{project_id}/risks", response_model=list[RiskOut])
def list_risks(project_id: int, db: Session = Depends(get_db)):
    get_project_or_404(db, project_id)
    return db.query(Risk).filter(Risk.project_id == project_id).order_by(Risk.id).all()


@router.post("/api/v1/projects/{project_id}/risks", response_model=RiskOut, status_code=201)
def create_risk(project_id: int, payload: RiskCreate, db: Session = Depends(get_db), user: CurrentUser = Depends(get_current_user)):
    get_project_or_404(db, project_id)
    risk = Risk(project_id=project_id, requirement_id=payload.requirement_id, title=payload.title,
                failure_scenario=payload.failure_scenario, impact_area=payload.impact_area,
                severity=payload.severity, probability=payload.probability, detectability=payload.detectability,
                rps=payload.severity * payload.probability * payload.detectability,
                mitigation=payload.mitigation, testing_coverage=payload.testing_coverage,
                rationale=payload.rationale, status=payload.status or "Draft")
    db.add(risk)
    db.commit()
    db.refresh(risk)
    append_audit(db, project_id=project_id, actor=user.name, role=user.role, action="create_risk", entity_type="Risk", entity_id=str(risk.id), details=f"Created risk '{risk.title}' (RPS {risk.rps}).")
    db.commit()
    return risk


@router.patch("/api/v1/risks/{risk_id}", response_model=RiskOut)
def update_risk(risk_id: int, payload: RiskUpdate, db: Session = Depends(get_db), user: CurrentUser = Depends(get_current_user)):
    risk = db.get(Risk, risk_id)
    if not risk:
        raise HTTPException(status_code=404, detail=f"Risk {risk_id} not found.")
    data = payload.model_dump(exclude_unset=True)
    if data.get("status") in ("Approved", "Rejected") and user.role not in ("QA Reviewer", "Administrator"):
        raise HTTPException(status_code=403, detail="Only QA Reviewer or Administrator may approve or reject risks.")
    for field, value in data.items():
        setattr(risk, field, value)
    risk.rps = risk.severity * risk.probability * risk.detectability
    db.commit()
    db.refresh(risk)
    append_audit(db, project_id=risk.project_id, actor=user.name, role=user.role, action="update_risk", entity_type="Risk", entity_id=str(risk.id), details=f"Updated risk; status={risk.status}, RPS={risk.rps}.")
    db.commit()
    return risk


@router.post("/api/v1/projects/{project_id}/risks/generate", response_model=list[RiskOut], status_code=201)
def generate_risks(project_id: int, db: Session = Depends(get_db), user: CurrentUser = Depends(get_current_user)):
    get_project_or_404(db, project_id)
    reqs = db.query(Requirement).filter(Requirement.project_id == project_id).order_by(Requirement.id).all()
    if not reqs:
        raise HTTPException(status_code=400, detail="Project has no requirements to generate risks from.")
    req_dicts = [{"id": r.id, "req_id": r.req_id, "title": r.title, "description": r.description,
                  "category": r.category, "acceptance_criteria": r.acceptance_criteria} for r in reqs]
    result = ai_service.generate_risks(req_dicts)
    analysis = AIAnalysis(project_id=project_id, requirement_id=None, kind="risk_assessment",
                          model=result["model"], prompt_version=ai_service.PROMPT_VERSION,
                          output=result["output"], citations=result["citations"])
    db.add(analysis)
    created: list[Risk] = []
    for item in result["output"].get("risks", []):
        # Skip if an identical risk already exists for this requirement.
        existing = db.query(Risk).filter(
            Risk.project_id == project_id, Risk.requirement_id == item.get("requirement_id"),
            Risk.title == item["title"]).first()
        if existing:
            continue
        risk = Risk(project_id=project_id, requirement_id=item.get("requirement_id"), title=item["title"],
                    failure_scenario=item.get("failure_scenario"), impact_area=item.get("impact_area", "product_quality"),
                    severity=item["severity"], probability=item["probability"], detectability=item["detectability"],
                    rps=item["severity"] * item["probability"] * item["detectability"],
                    mitigation=item.get("mitigation"), testing_coverage=item.get("testing_coverage"),
                    rationale=item.get("rationale"), status=item.get("status", "Draft"))
        db.add(risk)
        created.append(risk)
    db.commit()
    for r in created:
        db.refresh(r)
    append_audit(db, project_id=project_id, actor=user.name, role=user.role, action="generate_risks", entity_type="Risk", entity_id=str(analysis.id), details=f"Generated {len(created)} risks using model {result['model']}.")
    db.commit()
    return created
