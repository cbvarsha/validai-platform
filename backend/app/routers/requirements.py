"""Requirement endpoints + AI review."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..audit import append_audit
from ..auth import CurrentUser, get_current_user, require_admin
from ..database import get_db
from ..models import AIAnalysis, Requirement
from ..schemas import AIAnalysisOut, RequirementCreate, RequirementOut, RequirementUpdate
from ..services import ai_service
from .common import get_project_or_404, next_id

router = APIRouter(tags=["requirements"])


def _req_dict(r: Requirement) -> dict:
    return {"id": r.id, "req_id": r.req_id, "title": r.title, "description": r.description,
            "category": r.category, "priority": r.priority, "status": r.status,
            "acceptance_criteria": r.acceptance_criteria, "version": r.version}


@router.get("/api/v1/projects/{project_id}/requirements", response_model=list[RequirementOut])
def list_requirements(project_id: int, db: Session = Depends(get_db)):
    get_project_or_404(db, project_id)
    return db.query(Requirement).filter(Requirement.project_id == project_id).order_by(Requirement.id).all()


@router.post("/api/v1/projects/{project_id}/requirements", response_model=RequirementOut, status_code=201)
def create_requirement(project_id: int, payload: RequirementCreate, db: Session = Depends(get_db), user: CurrentUser = Depends(get_current_user)):
    get_project_or_404(db, project_id)
    req = Requirement(
        project_id=project_id,
        req_id=next_id(db, Requirement, project_id, "REQ"),
        title=payload.title, description=payload.description, category=payload.category,
        priority=payload.priority, status=payload.status or "Draft",
        acceptance_criteria=payload.acceptance_criteria, version=1,
    )
    db.add(req)
    db.commit()
    db.refresh(req)
    append_audit(db, project_id=project_id, actor=user.name, role=user.role, action="create_requirement", entity_type="Requirement", entity_id=str(req.id), details=f"Created {req.req_id}: {req.title}.")
    db.commit()
    return req


@router.get("/api/v1/requirements/{requirement_id}", response_model=RequirementOut)
def get_requirement(requirement_id: int, db: Session = Depends(get_db)):
    req = db.get(Requirement, requirement_id)
    if not req:
        raise HTTPException(status_code=404, detail=f"Requirement {requirement_id} not found.")
    return req


@router.patch("/api/v1/requirements/{requirement_id}", response_model=RequirementOut)
def update_requirement(requirement_id: int, payload: RequirementUpdate, db: Session = Depends(get_db), user: CurrentUser = Depends(get_current_user)):
    req = db.get(Requirement, requirement_id)
    if not req:
        raise HTTPException(status_code=404, detail=f"Requirement {requirement_id} not found.")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(req, field, value)
    db.commit()
    db.refresh(req)
    append_audit(db, project_id=req.project_id, actor=user.name, role=user.role, action="update_requirement", entity_type="Requirement", entity_id=str(req.id), details=f"Updated {req.req_id}.")
    db.commit()
    return req


@router.delete("/api/v1/requirements/{requirement_id}", status_code=204)
def delete_requirement(requirement_id: int, db: Session = Depends(get_db), _admin: CurrentUser = Depends(require_admin), user: CurrentUser = Depends(get_current_user)):
    req = db.get(Requirement, requirement_id)
    if not req:
        raise HTTPException(status_code=404, detail=f"Requirement {requirement_id} not found.")
    project_id, req_id = req.project_id, req.req_id
    db.delete(req)
    db.commit()
    append_audit(db, project_id=project_id, actor=user.name, role=user.role, action="delete_requirement", entity_type="Requirement", entity_id=str(requirement_id), details=f"Deleted {req_id}.")
    db.commit()
    return None


@router.post("/api/v1/projects/{project_id}/requirements/{requirement_id}/ai-review", response_model=AIAnalysisOut, status_code=201)
def ai_review_requirement(project_id: int, requirement_id: int, db: Session = Depends(get_db), user: CurrentUser = Depends(get_current_user)):
    get_project_or_404(db, project_id)
    req = db.get(Requirement, requirement_id)
    if not req or req.project_id != project_id:
        raise HTTPException(status_code=404, detail=f"Requirement {requirement_id} not found in project {project_id}.")
    all_reqs = db.query(Requirement).filter(Requirement.project_id == project_id).all()
    result = ai_service.analyze_requirement(_req_dict(req), [_req_dict(r) for r in all_reqs])
    analysis = AIAnalysis(
        project_id=project_id, requirement_id=req.id, kind="requirements_review",
        model=result["model"], prompt_version=ai_service.PROMPT_VERSION,
        output=result["output"], citations=result["citations"],
    )
    db.add(analysis)
    db.commit()
    db.refresh(analysis)
    append_audit(db, project_id=project_id, actor=user.name, role=user.role, action="ai_review_requirement", entity_type="AIAnalysis", entity_id=str(analysis.id), details=f"AI review of {req.req_id} using model {result['model']}.")
    db.commit()
    return analysis
