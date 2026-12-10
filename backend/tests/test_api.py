"""API tests for the ValidAI backend (TestClient, isolated test DB)."""
from app.audit import verify_chain
from app.database import SessionLocal
from app.models import AuditLog
from tests.conftest import ADMIN, AUTHOR, QA


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_create_and_list_projects(client):
    r = client.post("/api/v1/projects", json={"name": "Alpha", "system_type": "LIMS"}, headers=AUTHOR)
    assert r.status_code == 201
    assert r.json()["status"] == "Draft"
    r = client.get("/api/v1/projects")
    assert r.status_code == 200
    assert any(p["name"] == "Alpha" for p in r.json())


def test_requirement_crud_and_req_id(client, project):
    r = client.post(f"/api/v1/projects/{project['id']}/requirements",
                    json={"title": "Audit trail", "description": "Record all changes.", "category": "Data Integrity",
                          "priority": "High", "acceptance_criteria": "Every change is logged."}, headers=AUTHOR)
    assert r.status_code == 201
    req = r.json()
    assert req["req_id"] == "REQ-001"
    assert req["version"] == 1
    r = client.get(f"/api/v1/projects/{project['id']}/requirements")
    assert len(r.json()) == 1
    r = client.patch(f"/api/v1/requirements/{req['id']}", json={"status": "In Review"}, headers=AUTHOR)
    assert r.status_code == 200
    assert r.json()["status"] == "In Review"


def test_ai_review_fallback_returns_real_flags(client, project, requirement):
    r = client.post(f"/api/v1/projects/{project['id']}/requirements/{requirement['id']}/ai-review", headers=AUTHOR)
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["model"] == "rule-based-fallback-v1"
    assert body["kind"] == "requirements_review"
    out = body["output"]
    # Real heuristic flags from the actual input text, not hardcoded demo answers.
    assert "user-friendly" in out["ambiguity_words_found"]
    assert "fast" in out["ambiguity_words_found"]
    assert out["missing_acceptance_criteria"] is True
    assert out["findings"], "expected findings for ambiguous text"
    assert "human review" in out["disclaimer"]
    assert body["citations"], "expected RAG citations"
    assert all(c["source"] in ("GAMP 5", "EU GMP Annex 11", "FDA 21 CFR Part 11", "ALCOA+") for c in body["citations"])


def test_ai_review_clean_requirement_has_no_ambiguity(client, project):
    r = client.post(f"/api/v1/projects/{project['id']}/requirements",
                    json={"title": "Export report as CSV within 5 seconds",
                          "description": "The system shall export the selected quality report as a CSV file within 5 seconds of the user request.",
                          "category": "Reporting", "priority": "Medium",
                          "acceptance_criteria": "CSV export completes within 5 seconds and matches the on-screen data."}, headers=AUTHOR)
    req = r.json()
    r = client.post(f"/api/v1/projects/{project['id']}/requirements/{req['id']}/ai-review", headers=AUTHOR)
    assert r.status_code == 201
    out = r.json()["output"]
    assert out["ambiguity_words_found"] == []
    assert out["missing_acceptance_criteria"] is False


def test_risk_rps_math(client, project, requirement):
    r = client.post(f"/api/v1/projects/{project['id']}/risks",
                    json={"requirement_id": requirement["id"], "title": "Bad import",
                          "failure_scenario": "Bad data imported.", "impact_area": "product_quality",
                          "severity": 4, "probability": 3, "detectability": 2,
                          "mitigation": "Validate imports."}, headers=AUTHOR)
    assert r.status_code == 201, r.text
    assert r.json()["rps"] == 24  # 4 * 3 * 2
    risk_id = r.json()["id"]
    r = client.patch(f"/api/v1/risks/{risk_id}", json={"severity": 5}, headers=AUTHOR)
    assert r.status_code == 200
    assert r.json()["rps"] == 30  # 5 * 3 * 2


def test_rbac_403_approve_risk_as_author(client, project, requirement):
    r = client.post(f"/api/v1/projects/{project['id']}/risks",
                    json={"requirement_id": requirement["id"], "title": "Risk A",
                          "failure_scenario": "x", "impact_area": "product_quality",
                          "severity": 2, "probability": 2, "detectability": 2}, headers=AUTHOR)
    risk_id = r.json()["id"]
    r = client.patch(f"/api/v1/risks/{risk_id}", json={"status": "Approved"}, headers=AUTHOR)
    assert r.status_code == 403
    r = client.patch(f"/api/v1/risks/{risk_id}", json={"status": "Approved"}, headers=QA)
    assert r.status_code == 200
    assert r.json()["status"] == "Approved"


def test_rbac_403_delete_requirement_as_author_and_admin_can(client, project, requirement):
    r = client.delete(f"/api/v1/requirements/{requirement['id']}", headers=AUTHOR)
    assert r.status_code == 403
    r = client.delete(f"/api/v1/requirements/{requirement['id']}", headers=QA)
    assert r.status_code == 403  # QA still cannot delete
    r = client.delete(f"/api/v1/requirements/{requirement['id']}", headers=ADMIN)
    assert r.status_code == 204


def test_rbac_403_approve_project_as_author(client, project):
    r = client.patch(f"/api/v1/projects/{project['id']}", json={"status": "Approved"}, headers=AUTHOR)
    assert r.status_code == 403
    r = client.patch(f"/api/v1/projects/{project['id']}", json={"status": "Approved"}, headers=QA)
    assert r.status_code == 200
    assert r.json()["status"] == "Approved"


def test_audit_hash_chain_verifies(client, project, requirement):
    client.post(f"/api/v1/projects/{project['id']}/risks",
                json={"title": "Risk A", "failure_scenario": "x", "impact_area": "product_quality",
                      "severity": 2, "probability": 2, "detectability": 2}, headers=AUTHOR)
    r = client.get(f"/api/v1/projects/{project['id']}/audit")
    assert r.status_code == 200
    entries = r.json()
    assert len(entries) >= 3  # project + requirement + risk
    assert entries[0]["prev_hash"] == "GENESIS"
    db = SessionLocal()
    try:
        rows = db.query(AuditLog).filter(AuditLog.project_id == project["id"]).order_by(AuditLog.id).all()
        assert verify_chain(rows) is True
        # Tamper with one entry: the chain must fail.
        rows[0].details = "tampered"
        assert verify_chain(rows) is False
    finally:
        db.close()
    r = client.get(f"/api/v1/projects/{project['id']}/audit/verify")
    assert r.json()["chain_valid"] is True


def test_rtm_endpoint(client, project, requirement):
    client.post(f"/api/v1/projects/{project['id']}/risks",
                json={"requirement_id": requirement["id"], "title": "Risk A", "failure_scenario": "x",
                      "impact_area": "data_integrity", "severity": 4, "probability": 2, "detectability": 2},
                headers=AUTHOR)
    client.post(f"/api/v1/projects/{project['id']}/test-cases",
                json={"requirement_id": requirement["id"], "type": "functional",
                      "objective": "Check login", "steps": ["Log in"], "expected_results": "Logged in."},
                headers=AUTHOR)
    r = client.get(f"/api/v1/projects/{project['id']}/rtm")
    assert r.status_code == 200
    rows = r.json()["rows"]
    assert len(rows) == 1
    assert rows[0]["req_id"] == "REQ-001"
    assert len(rows[0]["risks"]) == 1
    assert len(rows[0]["tests"]) == 1
    assert rows[0]["coverage"] == "Covered"


def test_csv_export(client, project, requirement):
    r = client.get(f"/api/v1/projects/{project['id']}/rtm/export?format=csv")
    assert r.status_code == 200
    assert "text/csv" in r.headers["content-type"]
    assert "attachment" in r.headers.get("content-disposition", "")
    lines = r.text.strip().splitlines()
    assert lines[0].startswith("req_id,requirement_title")
    assert any("REQ-001" in line for line in lines)


def test_dashboard(client, project, requirement):
    r = client.get(f"/api/v1/projects/{project['id']}/dashboard")
    assert r.status_code == 200
    d = r.json()
    assert d["counts"]["requirements"] == 1
    assert d["requirements_coverage_pct"] == 0.0
    assert d["risk_distribution"] == {"Low": 0, "Medium": 0, "High": 0}
    assert d["release_readiness"]["ready"] is False
    assert d["gaps"], "uncovered requirement should produce a gap"


def test_seed_demo_idempotent(client):
    r = client.post("/api/v1/seed/demo")
    assert r.status_code == 201, r.text
    pid = r.json()["id"]
    assert r.json()["name"] == "Batch Quality Analytics Dashboard — Demo"
    r2 = client.post("/api/v1/seed/demo")
    assert r2.status_code == 201
    assert r2.json()["id"] == pid  # idempotent: same project
    assert len(client.get(f"/api/v1/projects/{pid}/requirements").json()) == 8
    assert len(client.get(f"/api/v1/projects/{pid}/risks").json()) == 6
    assert len(client.get(f"/api/v1/projects/{pid}/test-cases").json()) == 10
    assert len(client.get(f"/api/v1/projects/{pid}/defects").json()) == 2
    approvals = client.get(f"/api/v1/projects/{pid}/approvals").json()
    assert len(approvals) == 2
    assert {a["status"] for a in approvals} == {"Approved", "Pending"}
    types = {t["type"] for t in client.get(f"/api/v1/projects/{pid}/test-cases").json()}
    assert {"SIT", "UAT", "functional", "negative", "boundary", "data_integrity", "access_control"} <= types


def test_knowledge_base(client):
    r = client.get("/api/v1/knowledge")
    assert r.status_code == 200
    entries = r.json()
    assert len(entries) >= 12
    assert {e["source"] for e in entries} <= {"GAMP 5", "EU GMP Annex 11", "FDA 21 CFR Part 11", "ALCOA+"}
    assert all({"id", "source", "topic", "summary", "guidance"} <= set(e) for e in entries)


def test_generate_risks_and_tests(client, project, requirement):
    r = client.post(f"/api/v1/projects/{project['id']}/risks/generate", headers=AUTHOR)
    assert r.status_code == 201, r.text
    risks = r.json()
    assert len(risks) == 1
    assert risks[0]["rps"] == risks[0]["severity"] * risks[0]["probability"] * risks[0]["detectability"]
    assert risks[0]["impact_area"] in ("patient_safety", "product_quality", "data_integrity")
    r = client.post(f"/api/v1/projects/{project['id']}/test-cases/generate", headers=AUTHOR)
    assert r.status_code == 201, r.text
    cases = r.json()
    assert len(cases) >= 1
    assert cases[0]["test_id"].startswith("TC-")
    assert cases[0]["steps"], "generated test case must have steps"
    assert cases[0]["requirement_id"] == requirement["id"]
