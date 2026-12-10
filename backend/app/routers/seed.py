"""Seed router: POST /api/v1/seed/demo (idempotent)."""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..database import get_db
from ..schemas import ProjectOut
from ..seed_data import seed_demo

router = APIRouter(tags=["seed"])


@router.post("/api/v1/seed/demo", response_model=ProjectOut, status_code=201)
def seed_demo_endpoint(db: Session = Depends(get_db)):
    return seed_demo(db)
