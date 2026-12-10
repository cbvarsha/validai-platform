"""Defect endpoints."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..audit import append_audit
from ..auth import CurrentUser, get_current_user
from ..database import get_db
from ..models import Defect
from ..schemas import DefectCreate, DefectOut, DefectUpdate
from .common import get_project_or_404

router = APIRouter(tags=["defects"])


@router.get("/api/v1/projects/{project_id}/defects", response_model=list[DefectOut])
def list_defects(project_id: int, db: Session = Depends(get_db)):
    get_project_or_404(db, project_id)
    return db.query(Defect).filter(Defect.project_id == project_id).order_by(Defect.id).all()


@router.post("/api/v1/projects/{project_id}/defects", response_model=DefectOut, status_code=201)
def create_defect(project_id: int, payload: DefectCreate, db: Session = Depends(get_db), user: CurrentUser = Depends(get_current_user)):
    get_project_or_404(db, project_id)
    defect = Defect(project_id=project_id, test_case_id=payload.test_case_id, title=payload.title,
                    description=payload.description, severity=payload.severity, status=payload.status or "Open")
    db.add(defect)
    db.commit()
    db.refresh(defect)
    append_audit(db, project_id=project_id, actor=user.name, role=user.role, action="create_defect", entity_type="Defect", entity_id=str(defect.id), details=f"Created defect '{defect.title}' (severity {defect.severity}).")
    db.commit()
    return defect


@router.patch("/api/v1/defects/{defect_id}", response_model=DefectOut)
def update_defect(defect_id: int, payload: DefectUpdate, db: Session = Depends(get_db), user: CurrentUser = Depends(get_current_user)):
    defect = db.get(Defect, defect_id)
    if not defect:
        raise HTTPException(status_code=404, detail=f"Defect {defect_id} not found.")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(defect, field, value)
    db.commit()
    db.refresh(defect)
    append_audit(db, project_id=defect.project_id, actor=user.name, role=user.role, action="update_defect", entity_type="Defect", entity_id=str(defect.id), details=f"Updated defect; status={defect.status}.")
    db.commit()
    return defect
