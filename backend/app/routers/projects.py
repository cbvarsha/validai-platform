"""Project endpoints."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..audit import append_audit
from ..auth import CurrentUser, get_current_user
from ..database import get_db
from ..models import Project
from ..schemas import ProjectCreate, ProjectOut, ProjectUpdate
from .common import get_project_or_404

router = APIRouter(prefix="/api/v1/projects", tags=["projects"])


@router.get("", response_model=list[ProjectOut])
def list_projects(db: Session = Depends(get_db)):
    return db.query(Project).order_by(Project.id).all()


@router.post("", response_model=ProjectOut, status_code=201)
def create_project(payload: ProjectCreate, db: Session = Depends(get_db), user: CurrentUser = Depends(get_current_user)):
    project = Project(name=payload.name, description=payload.description, system_type=payload.system_type, status=payload.status or "Draft")
    db.add(project)
    db.commit()
    db.refresh(project)
    append_audit(db, project_id=project.id, actor=user.name, role=user.role, action="create_project", entity_type="Project", entity_id=str(project.id), details=f"Created project '{project.name}'.")
    db.commit()
    return project


@router.get("/{project_id}", response_model=ProjectOut)
def get_project(project_id: int, db: Session = Depends(get_db)):
    return get_project_or_404(db, project_id)


@router.patch("/{project_id}", response_model=ProjectOut)
def update_project(project_id: int, payload: ProjectUpdate, db: Session = Depends(get_db), user: CurrentUser = Depends(get_current_user)):
    project = get_project_or_404(db, project_id)
    if payload.status == "Approved" and user.role not in ("QA Reviewer", "Administrator"):
        raise HTTPException(status_code=403, detail="Only QA Reviewer or Administrator may change project status to Approved.")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(project, field, value)
    db.commit()
    db.refresh(project)
    append_audit(db, project_id=project.id, actor=user.name, role=user.role, action="update_project", entity_type="Project", entity_id=str(project.id), details=f"Updated project; status={project.status}.")
    db.commit()
    return project
