"""Requirements Traceability Matrix (RTM) + CSV export."""
import csv
import io

from fastapi import APIRouter, Depends, Query
from fastapi.responses import PlainTextResponse
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Defect, Requirement, Risk, TestCase
from .common import get_project_or_404

router = APIRouter(tags=["rtm"])


def build_rtm(db: Session, project_id: int) -> list[dict]:
    reqs = db.query(Requirement).filter(Requirement.project_id == project_id).order_by(Requirement.id).all()
    risks = db.query(Risk).filter(Risk.project_id == project_id).all()
    tests = db.query(TestCase).filter(TestCase.project_id == project_id).all()
    defects = db.query(Defect).filter(Defect.project_id == project_id).all()
    rows = []
    for req in reqs:
        req_risks = [r for r in risks if r.requirement_id == req.id]
        req_tests = [t for t in tests if t.requirement_id == req.id]
        test_ids = {t.id for t in req_tests}
        req_defects = [d for d in defects if d.test_case_id in test_ids]
        results = {"Pass": 0, "Fail": 0, "Not Run": 0, "Blocked": 0}
        for t in req_tests:
            results[t.status] = results.get(t.status, 0) + 1
        covered = len(req_tests) > 0
        rows.append({
            "requirement_id": req.id,
            "req_id": req.req_id,
            "requirement_title": req.title,
            "requirement_status": req.status,
            "risks": [{"id": r.id, "title": r.title, "rps": r.rps, "status": r.status} for r in req_risks],
            "tests": [{"id": t.id, "test_id": t.test_id, "type": t.type, "status": t.status} for t in req_tests],
            "test_results": results,
            "defects": [{"id": d.id, "title": d.title, "severity": d.severity, "status": d.status} for d in req_defects],
            "coverage": "Covered" if covered else "Not covered",
        })
    return rows


@router.get("/api/v1/projects/{project_id}/rtm")
def get_rtm(project_id: int, db: Session = Depends(get_db)):
    get_project_or_404(db, project_id)
    return {"project_id": project_id, "rows": build_rtm(db, project_id)}


@router.get("/api/v1/projects/{project_id}/rtm/export")
def export_rtm(project_id: int, format: str = Query(default="csv"), db: Session = Depends(get_db)):
    get_project_or_404(db, project_id)
    if format.lower() != "csv":
        from fastapi import HTTPException
        raise HTTPException(status_code=400, detail="Only format=csv is supported.")
    rows = build_rtm(db, project_id)
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["req_id", "requirement_title", "requirement_status", "risks", "tests",
                     "pass", "fail", "not_run", "blocked", "defects", "coverage"])
    for row in rows:
        writer.writerow([
            row["req_id"], row["requirement_title"], row["requirement_status"],
            "; ".join(f"{r['title']} (RPS {r['rps']})" for r in row["risks"]),
            "; ".join(f"{t['test_id']} [{t['type']}]" for t in row["tests"]),
            row["test_results"].get("Pass", 0), row["test_results"].get("Fail", 0),
            row["test_results"].get("Not Run", 0), row["test_results"].get("Blocked", 0),
            "; ".join(f"{d['title']} ({d['status']})" for d in row["defects"]),
            row["coverage"],
        ])
    return PlainTextResponse(
        buf.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="rtm-project-{project_id}.csv"'},
    )
