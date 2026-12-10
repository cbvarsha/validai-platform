"""Approval endpoints."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..audit import append_audit
from ..auth import CurrentUser, get_current_user
from ..database import get_db
from ..models import Approval
from ..schemas import ApprovalCreate, ApprovalOut, ApprovalUpdate
from .common import get_project_or_404

router = APIRouter(tags=["approvals"])


@router.get("/api/v1/projects/{project_id}/approvals", response_model=list[ApprovalOut])
def list_approvals(project_id: int, db: Session = Depends(get_db)):
    get_project_or_404(db, project_id)
    return db.query(Approval).filter(Approval.project_id == project_id).order_by(Approval.id).all()


@router.post("/api/v1/projects/{project_id}/approvals", response_model=ApprovalOut, status_code=201)
def create_approval(project_id: int, payload: ApprovalCreate, db: Session = Depends(get_db), user: CurrentUser = Depends(get_current_user)):
    get_project_or_404(db, project_id)
    if payload.status in ("Approved", "Rejected") and user.role not in ("QA Reviewer", "Administrator"):
        raise HTTPException(status_code=403, detail="Only QA Reviewer or Administrator may approve or reject documents.")
    approval = Approval(project_id=project_id, document_type=payload.document_type, document_id=payload.document_id,
                        status=payload.status or "Pending", role=payload.role, reviewer=payload.reviewer,
                        comments=payload.comments)
    db.add(approval)
    db.commit()
    db.refresh(approval)
    append_audit(db, project_id=project_id, actor=user.name, role=user.role, action="create_approval", entity_type="Approval", entity_id=str(approval.id), details=f"Created approval for {approval.document_type} {approval.document_id} ({approval.status}).")
    db.commit()
    return approval


@router.patch("/api/v1/approvals/{approval_id}", response_model=ApprovalOut)
def update_approval(approval_id: int, payload: ApprovalUpdate, db: Session = Depends(get_db), user: CurrentUser = Depends(get_current_user)):
    approval = db.get(Approval, approval_id)
    if not approval:
        raise HTTPException(status_code=404, detail=f"Approval {approval_id} not found.")
    data = payload.model_dump(exclude_unset=True)
    if data.get("status") in ("Approved", "Rejected") and user.role not in ("QA Reviewer", "Administrator"):
        raise HTTPException(status_code=403, detail="Only QA Reviewer or Administrator may approve or reject documents.")
    for field, value in data.items():
        setattr(approval, field, value)
    db.commit()
    db.refresh(approval)
    append_audit(db, project_id=approval.project_id, actor=user.name, role=user.role, action="update_approval", entity_type="Approval", entity_id=str(approval.id), details=f"Updated approval; status={approval.status}.")
    db.commit()
    return approval
