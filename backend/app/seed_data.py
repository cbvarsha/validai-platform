"""Idempotent demo seed: fictional pharmaceutical batch quality analytics
dashboard. All data is fictional; no real company or client data.
Shared by scripts/seed_demo.py and POST /api/v1/seed/demo.
"""
from __future__ import annotations

from sqlalchemy.orm import Session

from .audit import append_audit
from .models import Approval, Defect, Project, Requirement, Risk, TestCase

DEMO_PROJECT_NAME = "Batch Quality Analytics Dashboard — Demo"

REQUIREMENTS = [
    ("User login and role-based access control",
     "The system shall authenticate users with unique credentials and restrict functions by role (Operator, QA Reviewer, Administrator).",
     "Security", "High", "Only authorised roles can access each function; unauthorised access attempts are denied and logged."),
    ("Audit trail for batch quality records",
     "The system shall record every creation, modification and deletion of a batch quality record with user, timestamp, old and new values.",
     "Data Integrity", "High", "Every change to a record appears in the audit trail with user, timestamp, old and new values."),
    ("Electronic signatures for batch disposition",
     "The system shall require an electronic signature, unique to the signer, before a batch disposition decision is recorded.",
     "Data Integrity", "High", "A disposition cannot be recorded without a valid electronic signature linked to the record."),
    ("Batch data import from manufacturing systems",
     "The system shall import batch data (batch ID, product, quantity, test results) from manufacturing systems and validate it on import.",
     "Integration", "High", "Imported records match the source file exactly; invalid records are rejected with an error and no partial data is stored."),
    ("Quality metrics calculation and dashboard",
     "The system shall calculate batch quality metrics (yield, out-of-specification rate, trend) and display them on a dashboard that updates within 5 seconds of new data.",
     "Functional", "Medium", "Dashboard metrics match independently calculated values and refresh within 5 seconds."),
    ("Quality reports and data export",
     "The system shall generate quality reports and export them as CSV or PDF, including the report parameters and generation timestamp.",
     "Reporting", "Medium", "Exported reports contain the correct data for the selected parameters and include a generation timestamp."),
    ("Data backup and restore",
     "The system shall back up all batch quality data daily and allow restore of a backup within 4 hours.",
     "Infrastructure", "Medium", "A daily backup exists and a restore of the latest backup completes within 4 hours with data verified."),
    ("ALCOA+ data integrity checks",
     "The system shall enforce ALCOA+ principles: records are attributable, legible, contemporaneous, original and accurate, and remain complete, consistent, enduring and available.",
     "Data Integrity", "High", "Each ALCOA+ attribute is demonstrable for a sample of records, including attribution and contemporaneous timestamps."),
]

# (req_index, title, failure_scenario, impact_area, severity, probability, detectability, mitigation, testing_coverage)
RISKS = [
    (0, "Unauthorised access to batch quality data",
     "An unauthorised user gains access to batch disposition functions and alters a batch decision.",
     "data_integrity", 4, 2, 2,
     "Enforce role-based access control, unique credentials and access logging; review access rights quarterly.",
     "Access-control and negative tests for every role."),
    (1, "Audit trail gaps hide record changes",
     "A record is changed without an audit trail entry, so the change cannot be detected or attributed.",
     "data_integrity", 5, 2, 4,
     "Make audit-trail logging mandatory at the data layer; verify audit completeness in testing and periodic review.",
     "Data-integrity tests that modify and delete records and verify the trail."),
    (2, "Electronic signature not linked to record",
     "A batch disposition is recorded with a signature that cannot be traced to the signer or the record.",
     "data_integrity", 5, 2, 3,
     "Bind the signature to the record and signer at the point of signing; require re-authentication.",
     "Data-integrity and negative tests on signature handling."),
    (3, "Incorrect batch data imported silently",
     "A malformed import file loads incorrect batch results without an error, corrupting quality metrics.",
     "product_quality", 4, 3, 4,
     "Validate every imported record against the schema and reject invalid files with a clear error; log import results.",
     "Boundary and negative import tests with malformed files."),
    (4, "Incorrect quality metric calculation",
     "A calculation error produces a wrong yield or out-of-specification rate, leading to a wrong batch disposition.",
     "patient_safety", 5, 2, 4,
     "Verify calculations against independently computed expected values; add boundary tests for edge inputs.",
     "Functional and boundary tests with independently calculated expected values."),
    (5, "Backup not restorable after data loss",
     "A backup is corrupt or incomplete, so batch quality data cannot be restored after a failure.",
     "product_quality", 4, 2, 4,
     "Test restore procedures regularly and verify restored data against the source.",
     "SIT restore test with data verification."),
]

# (req_index, risk_index|None, type, objective, steps, expected_results, status)
TEST_CASES = [
    (0, 0, "access_control",
     "Verify only authorised roles can access batch disposition functions.",
     ["Log in as an Operator and open the batch disposition screen.", "Attempt to approve a batch disposition.", "Log in as a QA Reviewer and repeat the attempt."],
     "Operator access is denied with a clear message; QA Reviewer can proceed.", "Not Run"),
    (1, 1, "data_integrity",
     "Verify every change to a batch quality record is recorded in the audit trail.",
     ["Create a batch quality record.", "Modify its test result and save.", "Delete a draft record.", "Open the audit trail and inspect the entries."],
     "Each change appears with user, timestamp, old and new values.", "Pass"),
    (2, 2, "data_integrity",
     "Verify a batch disposition requires a valid electronic signature linked to the record.",
     ["Open a batch awaiting disposition.", "Attempt to record a disposition without signing.", "Sign with a valid QA Reviewer signature and record the disposition."],
     "Disposition without a signature is rejected; the signed disposition is linked to the signer and record.", "Pass"),
    (3, 3, "negative",
     "Verify a malformed batch import file is rejected without partial data.",
     ["Prepare an import file with an invalid batch ID and a missing result field.", "Upload the file.", "Check the batch list and import log."],
     "The import is rejected with a clear error and no partial records are stored.", "Fail"),
    (3, 3, "boundary",
     "Verify import handles boundary quantities (zero and maximum batch size).",
     ["Prepare import files with quantity 0 and with the maximum allowed quantity.", "Import each file and verify the stored values."],
     "Both boundary values are accepted and stored exactly as provided.", "Not Run"),
    (4, 4, "functional",
     "Verify dashboard quality metrics match independently calculated values.",
     ["Load the standard test data set.", "Open the dashboard.", "Compare yield and out-of-specification rate with the independently calculated values."],
     "Dashboard values match the independent calculation exactly.", "Pass"),
    (4, 4, "SIT",
     "Verify the dashboard integrates with the manufacturing data feed end to end.",
     ["Connect the test manufacturing feed.", "Push a new batch result through the feed.", "Confirm the dashboard updates within 5 seconds."],
     "The dashboard reflects the new batch result within 5 seconds.", "Not Run"),
    (5, None, "UAT",
     "Verify a QA Reviewer can generate and export a quality report for acceptance.",
     ["Log in as a QA Reviewer.", "Select report parameters for the last 30 days.", "Export the report as CSV and as PDF."],
     "Both exports contain the correct data, parameters and generation timestamp.", "Not Run"),
    (6, 5, "functional",
     "Verify a daily backup can be restored within 4 hours with data verified.",
     ["Trigger a backup.", "Restore the backup to a test environment.", "Compare restored records with the source."],
     "Restore completes within 4 hours and restored data matches the source.", "Not Run"),
    (7, 1, "functional",
     "Verify ALCOA+ attributes are demonstrable for a sample of records.",
     ["Select a sample of batch records.", "Check attribution, timestamps, original values and completeness for each.", "Confirm records remain retrievable."],
     "Every sampled record is attributable, contemporaneous, complete and retrievable.", "Not Run"),
]

DEFECTS = [
    (3, "Malformed import file accepted partially",
     "Importing a file with an invalid batch ID stored the valid rows before failing, leaving partial data.",
     "High", "Open"),
    (0, "Operator can view disposition approval button",
     "The disposition approval button is visible to Operators (clicking it is denied, but the button should be hidden).",
     "Low", "In Progress"),
]

APPROVALS = [
    ("User Requirements Specification", "URS-001", "Approved", "QA Reviewer", "qa-reviewer", "Requirements reviewed and approved."),
    ("Validation Plan", "VP-001", "Pending", "QA Reviewer", None, "Awaiting QA review."),
]


def seed_demo(db: Session) -> Project:
    existing = db.query(Project).filter(Project.name == DEMO_PROJECT_NAME).first()
    if existing:
        return existing

    project = Project(
        name=DEMO_PROJECT_NAME,
        description="Fictional demo project: a dashboard for analysing pharmaceutical batch quality data (yield, out-of-specification rate, trends). All data is fictional.",
        system_type="Analytics Dashboard (GxP Computerised System)",
        status="Draft",
    )
    db.add(project)
    db.flush()

    req_objs: list[Requirement] = []
    for i, (title, desc, category, priority, criteria) in enumerate(REQUIREMENTS, start=1):
        req = Requirement(
            project_id=project.id, req_id=f"REQ-{i:03d}", title=title, description=desc,
            category=category, priority=priority, status="Draft",
            acceptance_criteria=criteria, version=1,
        )
        db.add(req)
        req_objs.append(req)
    db.flush()

    risk_objs: list[Risk] = []
    for req_idx, title, scenario, impact, sev, prob, det, mitigation, coverage in RISKS:
        risk = Risk(
            project_id=project.id, requirement_id=req_objs[req_idx].id, title=title,
            failure_scenario=scenario, impact_area=impact, severity=sev, probability=prob,
            detectability=det, rps=sev * prob * det, mitigation=mitigation,
            testing_coverage=coverage,
            rationale=f"Heuristic seed: severity {sev} for {impact}, probability {prob}, detectability {det}; RPS = {sev}x{prob}x{det} = {sev * prob * det}.",
            status="Draft",
        )
        db.add(risk)
        risk_objs.append(risk)
    db.flush()

    tc_objs: list[TestCase] = []
    for i, (req_idx, risk_idx, ttype, objective, steps, expected, status) in enumerate(TEST_CASES, start=1):
        tc = TestCase(
            project_id=project.id, requirement_id=req_objs[req_idx].id,
            risk_id=risk_objs[risk_idx].id if risk_idx is not None else None,
            test_id=f"TC-{i:03d}", type=ttype, objective=objective,
            preconditions="Test environment available; test user created; test data loaded.",
            test_data="Standard fictional batch test data set.",
            steps=steps, expected_results=expected, status=status,
        )
        db.add(tc)
        tc_objs.append(tc)
    db.flush()

    for tc_idx, title, desc, severity, status in DEFECTS:
        db.add(Defect(project_id=project.id, test_case_id=tc_objs[tc_idx].id, title=title,
                      description=desc, severity=severity, status=status))
    for doc_type, doc_id, status, role, reviewer, comments in APPROVALS:
        db.add(Approval(project_id=project.id, document_type=doc_type, document_id=doc_id,
                        status=status, role=role, reviewer=reviewer, comments=comments))
    db.flush()

    append_audit(db, project_id=project.id, actor="seed", role="Administrator",
                 action="seed_demo", entity_type="Project", entity_id=str(project.id),
                 details="Seeded fictional demo project with 8 requirements, 6 risks, 10 test cases, 2 defects, 2 approvals.")
    db.commit()
    db.refresh(project)
    return project
