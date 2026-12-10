"""Compliance dashboard + audit trail endpoints."""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..audit import verify_chain
from ..database import get_db
from ..models import Approval, AuditLog, Defect, Project, Requirement, Risk, TestCase
from ..schemas import AuditLogOut
from ..services.risk_engine import rps_band
from .common import get_project_or_404

router = APIRouter(tags=["dashboard"])


@router.get("/api/v1/projects/{project_id}/audit", response_model=list[AuditLogOut])
def list_audit(project_id: int, db: Session = Depends(get_db)):
    get_project_or_404(db, project_id)
    return db.query(AuditLog).filter(AuditLog.project_id == project_id).order_by(AuditLog.id).all()


@router.get("/api/v1/projects/{project_id}/audit/verify")
def verify_audit(project_id: int, db: Session = Depends(get_db)):
    get_project_or_404(db, project_id)
    entries = db.query(AuditLog).filter(AuditLog.project_id == project_id).order_by(AuditLog.id).all()
    return {"project_id": project_id, "entries": len(entries), "chain_valid": verify_chain(entries)}


@router.get("/api/v1/projects/{project_id}/dashboard")
def get_dashboard(project_id: int, db: Session = Depends(get_db)):
    project = get_project_or_404(db, project_id)
    reqs = db.query(Requirement).filter(Requirement.project_id == project_id).all()
    risks = db.query(Risk).filter(Risk.project_id == project_id).all()
    tests = db.query(TestCase).filter(TestCase.project_id == project_id).all()
    defects = db.query(Defect).filter(Defect.project_id == project_id).all()
    approvals = db.query(Approval).filter(Approval.project_id == project_id).all()

    covered_req_ids = {t.requirement_id for t in tests if t.requirement_id is not None}
    coverage_pct = round(100 * len(covered_req_ids) / len(reqs), 1) if reqs else 0.0

    risk_distribution = {"Low": 0, "Medium": 0, "High": 0}
    for r in risks:
        risk_distribution[rps_band(r.rps)] += 1

    test_counts = {"Pass": 0, "Fail": 0, "Not Run": 0, "Blocked": 0}
    for t in tests:
        test_counts[t.status] = test_counts.get(t.status, 0) + 1

    open_defects = [d for d in defects if d.status in ("Open", "In Progress")]
    pending_approvals = [a for a in approvals if a.status == "Pending"]
    unapproved_reqs = [r for r in reqs if r.status != "Approved"]
    unapproved_risks = [r for r in risks if r.status != "Approved"]
    uncovered = [r for r in reqs if r.id not in covered_req_ids]

    gaps: list[str] = []
    if uncovered:
        gaps.append(f"{len(uncovered)} requirement(s) have no linked test case: {', '.join(r.req_id for r in uncovered)}.")
    if unapproved_reqs:
        gaps.append(f"{len(unapproved_reqs)} requirement(s) are not yet Approved.")
    if unapproved_risks:
        gaps.append(f"{len(unapproved_risks)} risk(s) are not yet Approved.")
    if test_counts["Fail"] > 0:
        gaps.append(f"{test_counts['Fail']} test case(s) failed — resolve linked defects before release.")
    if test_counts["Not Run"] > 0:
        gaps.append(f"{test_counts['Not Run']} test case(s) have not been run.")
    if open_defects:
        gaps.append(f"{len(open_defects)} defect(s) still open.")
    if pending_approvals:
        gaps.append(f"{len(pending_approvals)} approval(s) still Pending.")
    if risk_distribution["High"] > 0:
        gaps.append(f"{risk_distribution['High']} high-RPS risk(s) require additional mitigation and review.")

    ready = not gaps
    return {
        "project_id": project.id,
        "project_name": project.name,
        "project_status": project.status,
        "counts": {
            "requirements": len(reqs),
            "risks": len(risks),
            "test_cases": len(tests),
            "defects": len(defects),
            "open_defects": len(open_defects),
            "approvals": len(approvals),
            "pending_approvals": len(pending_approvals),
        },
        "requirements_coverage_pct": coverage_pct,
        "requirements_covered": len(covered_req_ids),
        "risk_distribution": risk_distribution,
        "test_results": test_counts,
        "release_readiness": {
            "ready": ready,
            "summary": "Ready for release." if ready else "Not ready for release — see gaps.",
        },
        "gaps": gaps,
    }
