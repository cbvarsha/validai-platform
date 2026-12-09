# ValidAI — API Reference

Base URL (local): `http://localhost:8000`
Base path for most endpoints: `/api/v1` (`GET /health` is at the root).

Interactive docs (when the backend is running): `http://localhost:8000/docs` (Swagger UI) and `http://localhost:8000/redoc`.

> **Verification status (2026-12-09):** the paths, methods, field names, and status codes below were checked against the implemented backend (`backend/app/routers/`, `schemas.py`, `models.py`) and the frontend client (`frontend/src/lib/api.ts`). Where an endpoint exists only in the shared contract and is not yet implemented or not used by the frontend (e.g. single-resource GETs for risks/test cases/defects), it is marked *(contract — not yet verified in code)*. If anything here disagrees with the live OpenAPI docs at `/docs`, the live docs are authoritative.

> **Note on the examples below:** all project/requirement data is fictional, from the seeded demo project (a pharmaceutical batch quality analytics dashboard).

## Authentication & headers

v1 has **no real authentication**. Roles are header-based demo roles:

| Header | Required | Example | Description |
|---|---|---|---|
| `X-User-Role` | No (defaults to `Author`) | `Author`, `QA Reviewer`, `Administrator` | Caller's role; enforced server-side. An invalid role returns `400`. |
| `X-User-Name` | No (defaults to `demo-user`) | `Varsha Balaji` | Caller's display name; recorded in the audit trail |
| `Content-Type` | For POST/PATCH with a body | `application/json` | |

`GET /health` requires no headers. Endpoints that change approval state return **403 Forbidden** when the caller's role may not perform them (only QA Reviewer and Administrator may approve; only Administrator may delete a requirement).

## Common status codes

| Code | Meaning |
|---|---|
| 200 | OK |
| 201 | Created |
| 204 | No content (successful delete) |
| 400 | Validation error (e.g. invalid role header, missing/invalid fields) |
| 403 | Forbidden — role may not perform this action |
| 404 | Not found |
| 422 | Unprocessable entity (request body failed Pydantic validation) |
| 500 | Server error |

Error responses are JSON: `{"detail": "<message>"}`.

## Health

### `GET /health`

```http
GET /health
```

Response `200`:

```json
{
  "status": "ok"
}
```

## Projects

### `GET /api/v1/projects` — list projects

```http
GET /api/v1/projects
X-User-Role: Author
X-User-Name: Varsha Balaji
```

Response `200`:

```json
[
  {
    "id": 1,
    "name": "Batch Quality Analytics Dashboard",
    "description": "Fictional dashboard for monitoring pharmaceutical batch quality attributes.",
    "system_type": "GAMP Category 5 — custom application",
    "status": "Draft",
    "created_at": "2026-12-09T10:00:00Z"
  }
]
```

Project `status` values: `Draft` / `In Review` / `Approved` / `Rejected`.

### `POST /api/v1/projects` — create a project

```http
POST /api/v1/projects
X-User-Role: Author
X-User-Name: Varsha Balaji
Content-Type: application/json

{
  "name": "Batch Quality Analytics Dashboard",
  "description": "Fictional dashboard for monitoring pharmaceutical batch quality attributes.",
  "system_type": "GAMP Category 5 — custom application"
}
```

Response `201`: the created project object (as above, with its new `id`; `status` defaults to `Draft`).

### `GET /api/v1/projects/{id}` — get one project

Response `200`: the project object. `404` if the id does not exist.

### `PATCH /api/v1/projects/{id}` — update a project

```http
PATCH /api/v1/projects/1
X-User-Role: QA Reviewer
X-User-Name: Varsha Balaji
Content-Type: application/json

{
  "status": "Approved"
}
```

Response `200`: the updated project object. Setting `status` to `Approved` as an `Author` returns `403`:

```json
{"detail": "Only QA Reviewer or Administrator may change project status to Approved."}
```

There is no `DELETE /projects/{id}` endpoint in the implemented backend.

## Requirements

Requirement references (`req_id`, e.g. `REQ-001`) are auto-generated per project by the backend; do not send `req_id` on create.

### `GET /api/v1/projects/{project_id}/requirements` — list requirements

Response `200`:

```json
[
  {
    "id": 1,
    "project_id": 1,
    "req_id": "REQ-001",
    "title": "Batch trend chart displays Cp/Cpk",
    "description": "The dashboard shall display a trend chart of batch potency with Cp and Cpk values calculated per batch.",
    "category": "functional",
    "priority": "High",
    "status": "Approved",
    "acceptance_criteria": "Chart renders within 2 seconds for 100 batches; Cp/Cpk match independently calculated values.",
    "version": 1
  }
]
```

### `POST /api/v1/projects/{project_id}/requirements` — create a requirement

```http
POST /api/v1/projects/1/requirements
X-User-Role: Author
X-User-Name: Varsha Balaji
Content-Type: application/json

{
  "title": "Out-of-specification batches are flagged",
  "description": "The dashboard shall flag any batch whose potency falls outside the approved specification limits.",
  "category": "functional",
  "priority": "High",
  "acceptance_criteria": "Any batch outside limits is shown with a red flag on the dashboard."
}
```

Response `201`: the created requirement (`status` defaults to `Draft`, `version` is `1`, `req_id` is assigned by the backend).

### `GET /api/v1/requirements/{id}` — get one requirement

Response `200`: the requirement object. `404` if not found.

### `PATCH /api/v1/requirements/{id}` — update a requirement

Body: any of `title`, `description`, `category`, `priority`, `status`, `acceptance_criteria`, `version`. Response `200`: the updated requirement.

### `DELETE /api/v1/requirements/{id}` — delete a requirement

```http
DELETE /api/v1/requirements/1
X-User-Role: Administrator
X-User-Name: Varsha Balaji
```

Response `204` (no body). **Administrator only** — any other role gets `403`.

### `POST /api/v1/projects/{project_id}/requirements/{requirement_id}/ai-review` — AI review of a requirement

```http
POST /api/v1/projects/1/requirements/1/ai-review
X-User-Role: Author
X-User-Name: Varsha Balaji
```

Response `201` — an `AIAnalysis` record:

```json
{
  "id": 1,
  "project_id": 1,
  "requirement_id": 1,
  "kind": "requirements_review",
  "model": "rule-based-fallback-v1",
  "prompt_version": "v1",
  "output": {
    "verdict": "needs_revision",
    "findings": [
      {
        "category": "testability",
        "severity": "medium",
        "message": "The requirement does not state how Cp/Cpk are calculated or which specification limits apply."
      },
      {
        "category": "completeness",
        "severity": "low",
        "message": "No acceptance criterion is given for chart rendering time."
      }
    ],
    "suggestions": [
      "State the Cp/Cpk formula and the specification limits it is calculated against.",
      "Add an acceptance criterion, e.g. 'chart renders within 2 seconds for 100 batches'."
    ],
    "fallback": true,
    "fallback_reason": "No LLM API key configured (or the LLM call failed); rule-based analysis was used."
  },
  "citations": [
    {"source": "GAMP 5", "topic": "Requirements should be clear, unambiguous and testable"},
    {"source": "ALCOA+", "topic": "Data should be complete and consistent"}
  ],
  "created_at": "2026-12-09T10:06:00Z"
}
```

- `model` is the LLM model name (e.g. `gpt-4o-mini`) when an LLM key is configured, or `rule-based-fallback-v1` otherwise. The UI must display this label.
- `kind` for this endpoint is `requirements_review`. Other AI kinds are `risk_assessment`, `test_generation`, `rtm_summary`.
- The analysis is stored and the event is written to the audit trail.

## Risks

Risk priority score (`rps`) is computed by the backend as `severity × probability × detectability` (each 1–5); do not send it on create.

### `GET /api/v1/projects/{project_id}/risks` — list risks

Response `200`:

```json
[
  {
    "id": 1,
    "project_id": 1,
    "requirement_id": 1,
    "title": "Incorrect Cp/Cpk calculation misleads batch release",
    "failure_scenario": "If Cp/Cpk are calculated with the wrong specification limits, an out-of-specification batch could appear acceptable.",
    "impact_area": "product_quality",
    "severity": 5,
    "probability": 2,
    "detectability": 3,
    "rps": 30,
    "mitigation": "Verify calculation against approved specification limits in test case TC-001; independent review of the calculation logic.",
    "testing_coverage": "TC-001",
    "rationale": "Severity is 5 because a wrong release decision affects product quality.",
    "status": "Draft"
  }
]
```

`impact_area` values: `patient_safety` / `product_quality` / `data_integrity` (other values may be accepted; these are the GAMP 5 categories used by the demo).

### `POST /api/v1/projects/{project_id}/risks` — create a risk

Body: `requirement_id` (optional), `title`, `failure_scenario` (optional), `impact_area`, `severity` (1–5), `probability` (1–5), `detectability` (1–5), `mitigation` (optional), `testing_coverage` (optional), `rationale` (optional). Response `201`: the created risk with its computed `rps`.

### `GET /api/v1/risks/{id}` — get one risk *(contract — not yet verified in code)*

Response `200`: the risk object. `404` if not found.

### `PATCH /api/v1/risks/{id}` — update a risk

Body: any of the create fields. Response `200`: the updated risk (`rps` is recomputed if a score changes).

### `POST /api/v1/projects/{project_id}/risks/generate` — AI-generate risks

```http
POST /api/v1/projects/1/risks/generate
X-User-Role: Author
X-User-Name: Varsha Balaji
```

Response `200`: a list of generated `Risk` objects (same shape as above), each created as `Draft`. The generation is recorded as an `AIAnalysis` with `kind: risk_assessment`; its `model` is the LLM model or `rule-based-fallback-v1`, with citations included. Generated risks must be reviewed and approved by a human.

## Test cases

Test references (`test_id`, e.g. `TC-001`) are auto-generated per project by the backend.

### `GET /api/v1/projects/{project_id}/test-cases` — list test cases

Response `200`:

```json
[
  {
    "id": 1,
    "project_id": 1,
    "requirement_id": 1,
    "risk_id": 1,
    "test_id": "TC-001",
    "type": "functional",
    "objective": "Confirm the dashboard calculates and displays Cp/Cpk correctly for a batch with known values.",
    "preconditions": "User is logged in; demo batch BATCH-2026-001 with known potency values exists.",
    "test_data": "BATCH-2026-001, expected Cp 1.67, Cpk 1.45",
    "steps": [
      "Open the batch trend chart for BATCH-2026-001.",
      "Read the displayed Cp and Cpk values."
    ],
    "expected_results": "Chart loads within 2 seconds; Cp = 1.67 and Cpk = 1.45, matching the independently calculated values.",
    "actual_results": null,
    "status": "Not Run",
    "evidence": null,
    "reviewer_comments": null
  }
]
```

Test `type` values: `SIT` / `UAT` / `functional` / `negative` / `boundary` / `data_integrity` / `access_control`. Test `status` values: `Not Run` / `Pass` / `Fail` / `Blocked`.

### `POST /api/v1/projects/{project_id}/test-cases` — create a test case

Body: `requirement_id` (optional), `risk_id` (optional), `type` (default `functional`), `objective`, `preconditions` (optional), `test_data` (optional), `steps` (list of strings), `expected_results` (optional), `actual_results` (optional), `status` (default `Not Run`), `evidence` (optional), `reviewer_comments` (optional). Response `201`: the created test case.

### `GET /api/v1/test-cases/{id}` — get one test case *(contract — not yet verified in code)*

Response `200`: the test-case object. `404` if not found.

### `PATCH /api/v1/test-cases/{id}` — update a test case

Body: any of the create fields. Use this to record a test run: set `status` to `Pass` / `Fail` / `Blocked` and fill in `actual_results` (and `evidence`). Response `200`: the updated test case.

### `POST /api/v1/projects/{project_id}/test-cases/generate` — AI-generate test cases

```http
POST /api/v1/projects/1/test-cases/generate
X-User-Role: Author
X-User-Name: Varsha Balaji
```

Response `200`: a list of generated `TestCase` objects (same shape as above), each created as a draft (`status: Not Run`). Recorded as an `AIAnalysis` with `kind: test_generation`; `model` is the LLM model or `rule-based-fallback-v1`, with citations.

## RTM (Requirements Traceability Matrix)

### `GET /api/v1/projects/{project_id}/rtm` — get the RTM

```http
GET /api/v1/projects/1/rtm
X-User-Role: QA Reviewer
X-User-Name: Varsha Balaji
```

Response `200` — a list of rows, one per requirement:

```json
[
  {
    "requirement_id": 1,
    "req_id": "REQ-001",
    "requirement_title": "Batch trend chart displays Cp/Cpk",
    "requirement_status": "Approved",
    "risks": [{"id": 1, "title": "Incorrect Cp/Cpk calculation misleads batch release"}],
    "tests": [{"id": 1, "test_id": "TC-001", "status": "Not Run"}],
    "test_results": {},
    "defects": [],
    "coverage": "covered"
  },
  {
    "requirement_id": 2,
    "req_id": "REQ-002",
    "requirement_title": "Out-of-specification batches are flagged",
    "requirement_status": "Draft",
    "risks": [],
    "tests": [],
    "test_results": {},
    "defects": [],
    "coverage": "gap"
  }
]
```

`coverage` is `"covered"` when a requirement has at least one test case, otherwise `"gap"`.

### `GET /api/v1/projects/{project_id}/rtm/export?format=csv` — export the RTM as CSV

```http
GET /api/v1/projects/1/rtm/export?format=csv
X-User-Role: QA Reviewer
X-User-Name: Varsha Balaji
```

Response `200`, `Content-Type: text/csv`, with a `Content-Disposition: attachment` header. Body (example):

```csv
requirement_ref,requirement_title,requirement_status,risk_refs,test_case_refs,defect_refs,coverage
REQ-001,Batch trend chart displays Cp/Cpk,Approved,RSK-001,TC-001,,covered
REQ-002,Out-of-specification batches are flagged,Draft,,,,gap
```

`format` other than `csv` returns `400`.

## Defects

### `GET /api/v1/projects/{project_id}/defects` — list defects

Response `200`:

```json
[
  {
    "id": 1,
    "project_id": 1,
    "test_case_id": 1,
    "title": "Cp value differs from independent calculation",
    "description": "Displayed Cp is 1.72; independently calculated Cp is 1.67 for BATCH-2026-001.",
    "severity": "Major",
    "status": "Open"
  }
]
```

Defect `status` values: `Open` / `In Progress` / `Resolved` / `Closed`.

### `POST /api/v1/projects/{project_id}/defects` — create a defect

Body: `test_case_id` (optional), `title`, `description` (optional), `severity` (optional), `status` (default `Open`). Response `201`: the created defect.

### `GET /api/v1/defects/{id}` — get one defect *(contract — not yet verified in code)*

Response `200`: the defect object. `404` if not found.

### `PATCH /api/v1/defects/{id}` — update a defect

Body: any of `test_case_id`, `title`, `description`, `severity`, `status`. Response `200`: the updated defect.

## Approvals

Approvals reference a deliverable generically via `document_type` (e.g. `requirement`, `risk`, `test_case`, `project`) and `document_id` (the deliverable's id, as a string). A `project` approval is the human release approval.

### `GET /api/v1/projects/{project_id}/approvals` — list approvals

Response `200`:

```json
[
  {
    "id": 1,
    "project_id": 1,
    "document_type": "requirement",
    "document_id": "1",
    "status": "Approved",
    "role": "QA Reviewer",
    "reviewer": "Varsha Balaji",
    "comments": "Requirement is clear and testable after revision."
  }
]
```

Approval `status` values: `Pending` / `Approved` / `Rejected`.

### `POST /api/v1/projects/{project_id}/approvals` — record an approval decision

```http
POST /api/v1/projects/1/approvals
X-User-Role: QA Reviewer
X-User-Name: Varsha Balaji
Content-Type: application/json

{
  "document_type": "requirement",
  "document_id": "1",
  "status": "Approved",
  "comments": "Requirement is clear and testable after revision."
}
```

Response `201`: the created approval. `role` and `reviewer` are taken from the request headers when not supplied in the body. The decision is written to the audit trail.

Recording an approval as an `Author` returns **403 Forbidden** (approvals require QA Reviewer or Administrator).

### `GET /api/v1/approvals/{id}` — get one approval *(contract — not yet verified in code)*

Response `200`: the approval object. `404` if not found.

### `PATCH /api/v1/approvals/{id}` — update an approval

Body: any of `document_type`, `document_id`, `status`, `role`, `reviewer`, `comments`. Response `200`: the updated approval.

## Audit trail

### `GET /api/v1/projects/{project_id}/audit` — list audit entries

```http
GET /api/v1/projects/1/audit
X-User-Role: QA Reviewer
X-User-Name: Varsha Balaji
```

Response `200` (newest first):

```json
[
  {
    "id": 3,
    "project_id": 1,
    "actor": "Varsha Balaji",
    "role": "QA Reviewer",
    "action": "approval.granted",
    "entity_type": "requirement",
    "entity_id": "1",
    "details": "Approved REQ-001: Batch trend chart displays Cp/Cpk.",
    "timestamp": "2026-12-09T10:30:00Z",
    "prev_hash": "9f2c…",
    "hash": "a41d…"
  }
]
```

Entries are append-only and hash-chained (see [architecture.md](architecture.md)). There is no endpoint to edit or delete audit entries.

## Dashboard

### `GET /api/v1/projects/{project_id}/dashboard` — project compliance summary

```http
GET /api/v1/projects/1/dashboard
X-User-Role: QA Reviewer
X-User-Name: Varsha Balaji
```

Response `200`:

```json
{
  "counts": {
    "requirements": 2,
    "requirements_approved": 1,
    "risks": 2,
    "test_cases": 1,
    "defects_open": 1,
    "approvals": 1
  },
  "coverage_pct": 50,
  "risk_distribution": {
    "product_quality": 1,
    "data_integrity": 1
  },
  "test_results": {
    "Not Run": 1,
    "Pass": 0,
    "Fail": 0,
    "Blocked": 0
  },
  "readiness": "Not ready — 1 requirement without test coverage.",
  "gaps": [
    "REQ-002 has no test case."
  ]
}
```

The exact keys inside `counts` follow the implemented dashboard service; `coverage_pct`, `risk_distribution`, `test_results`, `readiness`, and `gaps` are always present.

## Knowledge base

### `GET /api/v1/knowledge` — list guidance excerpts

```http
GET /api/v1/knowledge
X-User-Role: Author
X-User-Name: Varsha Balaji
```

Response `200`:

```json
[
  {
    "id": "KB-001",
    "source": "GAMP 5",
    "topic": "Risk-based approach to validation",
    "summary": "GAMP 5 promotes a risk-based approach: validation effort should be scaled to the risk to patient safety, product quality and data integrity, using risk assessment to focus testing where failure matters most.",
    "guidance": "Document the risk assessment for each requirement, score severity, probability and detectability, and use the resulting risk priority score to prioritise test coverage."
  }
]
```

The knowledge base is a curated JSON file (`backend/app/data/knowledge_base.json`, 14 entries in v1) served by the backend; it is not a database table. Entries are used as RAG citations by the AI features.

## Seed demo data

### `POST /api/v1/seed/demo` — seed the fictional demo project

```http
POST /api/v1/seed/demo
X-User-Role: Administrator
X-User-Name: Varsha Balaji
```

Response: the seeded demo `Project` object (same shape as `GET /projects/{id}`), e.g.:

```json
{
  "id": 1,
  "name": "Batch Quality Analytics Dashboard",
  "description": "Fictional dashboard for monitoring pharmaceutical batch quality attributes.",
  "system_type": "GAMP Category 5 — custom application",
  "status": "Draft",
  "created_at": "2026-12-09T10:00:00Z"
}
```

The demo project is fictional (pharmaceutical batch quality analytics dashboard). Re-seeding is idempotent: if the demo project already exists it is returned without duplicating its data. Seeding requires the `Administrator` role (`403` otherwise).
