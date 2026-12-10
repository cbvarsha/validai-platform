"""Test-case endpoints + AI test generation."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..audit import append_audit
from ..auth import CurrentUser, get_current_user
from ..database import get_db
from ..models import AIAnalysis, Requirement, Risk, TestCase
from ..schemas import TestCaseCreate, TestCaseOut, TestCaseUpdate
from ..services import ai_service
from .common import get_project_or_404, next_id

router = APIRouter(tags=["test-cases"])

# Recording a Pass/Fail result is a QA disposition: only QA Reviewer or
# Administrator may set it. Authors may still draft/edit test cases.
RESULT_STATUSES = ("Pass", "Fail")


@router.get("/api/v1/projects/{project_id}/test-cases", response_model=list[TestCaseOut])
def list_test_cases(project_id: int, db: Session = Depends(get_db)):
    get_project_or_404(db, project_id)
    return db.query(TestCase).filter(TestCase.project_id == project_id).order_by(TestCase.id).all()


@router.post("/api/v1/projects/{project_id}/test-cases", response_model=TestCaseOut, status_code=201)
def create_test_case(project_id: int, payload: TestCaseCreate, db: Session = Depends(get_db), user: CurrentUser = Depends(get_current_user)):
    get_project_or_404(db, project_id)
    if payload.status in RESULT_STATUSES and user.role not in ("QA Reviewer", "Administrator"):
        raise HTTPException(status_code=403, detail="Only QA Reviewer or Administrator may record a Pass/Fail test result.")
    tc = TestCase(
        project_id=project_id, requirement_id=payload.requirement_id, risk_id=payload.risk_id,
        test_id=next_id(db, TestCase, project_id, "TC", field="test_id"),
        type=payload.type, objective=payload.objective, preconditions=payload.preconditions,
        test_data=payload.test_data, steps=payload.steps, expected_results=payload.expected_results,
        actual_results=payload.actual_results, status=payload.status or "Not Run",
        evidence=payload.evidence, reviewer_comments=payload.reviewer_comments,
    )
    db.add(tc)
    db.commit()
    db.refresh(tc)
    append_audit(db, project_id=project_id, actor=user.name, role=user.role, action="create_test_case", entity_type="TestCase", entity_id=str(tc.id), details=f"Created {tc.test_id} ({tc.type}).")
    db.commit()
    return tc


@router.patch("/api/v1/test-cases/{test_case_id}", response_model=TestCaseOut)
def update_test_case(test_case_id: int, payload: TestCaseUpdate, db: Session = Depends(get_db), user: CurrentUser = Depends(get_current_user)):
    tc = db.get(TestCase, test_case_id)
    if not tc:
        raise HTTPException(status_code=404, detail=f"Test case {test_case_id} not found.")
    data = payload.model_dump(exclude_unset=True)
    if data.get("status") in RESULT_STATUSES and user.role not in ("QA Reviewer", "Administrator"):
        raise HTTPException(status_code=403, detail="Only QA Reviewer or Administrator may record a Pass/Fail test result.")
    for field, value in data.items():
        setattr(tc, field, value)
    db.commit()
    db.refresh(tc)
    append_audit(db, project_id=tc.project_id, actor=user.name, role=user.role, action="update_test_case", entity_type="TestCase", entity_id=str(tc.id), details=f"Updated {tc.test_id}; status={tc.status}.")
    db.commit()
    return tc


@router.post("/api/v1/projects/{project_id}/test-cases/generate", response_model=list[TestCaseOut], status_code=201)
def generate_test_cases(project_id: int, db: Session = Depends(get_db), user: CurrentUser = Depends(get_current_user)):
    get_project_or_404(db, project_id)
    reqs = db.query(Requirement).filter(Requirement.project_id == project_id).order_by(Requirement.id).all()
    approved = [r for r in reqs if r.status == "Approved"]
    usable = approved or reqs
    if not usable:
        raise HTTPException(status_code=400, detail="Project has no requirements to generate test cases from.")
    risks = db.query(Risk).filter(Risk.project_id == project_id).all()
    req_dicts = [{"id": r.id, "req_id": r.req_id, "title": r.title, "description": r.description,
                  "category": r.category, "acceptance_criteria": r.acceptance_criteria} for r in usable]
    risk_dicts = [{"id": r.id, "requirement_id": r.requirement_id, "title": r.title} for r in risks]
    result = ai_service.generate_tests(req_dicts, risk_dicts)
    analysis = AIAnalysis(project_id=project_id, requirement_id=None, kind="test_generation",
                          model=result["model"], prompt_version=ai_service.PROMPT_VERSION,
                          output=result["output"], citations=result["citations"])
    db.add(analysis)
    created: list[TestCase] = []
    for item in result["output"].get("test_cases", []):
        existing = db.query(TestCase).filter(
            TestCase.project_id == project_id, TestCase.requirement_id == item.get("requirement_id"),
            TestCase.type == item.get("type"), TestCase.objective == item.get("objective")).first()
        if existing:
            continue
        tc = TestCase(
            project_id=project_id, requirement_id=item.get("requirement_id"), risk_id=item.get("risk_id"),
            test_id=next_id(db, TestCase, project_id, "TC", field="test_id"),
            type=item.get("type", "functional"), objective=item.get("objective"),
            preconditions=item.get("preconditions"), test_data=item.get("test_data"),
            steps=item.get("steps"), expected_results=item.get("expected_results"),
            status=item.get("status", "Not Run"),
        )
        db.add(tc)
        db.flush()
        created.append(tc)
    db.commit()
    for tc in created:
        db.refresh(tc)
    append_audit(db, project_id=project_id, actor=user.name, role=user.role, action="generate_test_cases", entity_type="TestCase", entity_id=str(analysis.id), details=f"Generated {len(created)} test cases using model {result['model']}.")
    db.commit()
    return created
