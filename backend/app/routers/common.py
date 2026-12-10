"""Shared router helpers."""
from fastapi import HTTPException
from sqlalchemy.orm import Session

from ..models import Project


def get_project_or_404(db: Session, project_id: int) -> Project:
    project = db.get(Project, project_id)
    if not project:
        raise HTTPException(status_code=404, detail=f"Project {project_id} not found.")
    return project


def next_id(db: Session, model, project_id: int, prefix: str, field: str = "req_id") -> str:
    """Next sequential REQ-001 / TC-001 style id for a project."""
    existing = db.query(model).filter(model.project_id == project_id).all()
    nums = []
    for row in existing:
        val = getattr(row, field, "") or ""
        if val.startswith(prefix + "-"):
            try:
                nums.append(int(val.split("-")[1]))
            except (ValueError, IndexError):
                pass
    return f"{prefix}-{max(nums, default=0) + 1:03d}"
