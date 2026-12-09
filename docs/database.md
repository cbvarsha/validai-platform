# ValidAI — Database Design

> **Verification status (2026-12-09):** the tables and columns below were checked against the implemented SQLAlchemy models in `backend/app/models.py`. The live schema is authoritative; if the models change, update this document to match.

## Overview

ValidAI uses SQLAlchemy models with one table per core entity, plus `ai_analyses` for stored AI outputs and `audit_logs` for the hash-chained audit trail. The schema is created with SQLAlchemy `create_all` in v1 — **there is no Alembic in v1** (migrations are a planned future enhancement; see README).

- **Default database:** SQLite (`sqlite:///./validai.db`) for local development and demos.
- **Shared / production use:** PostgreSQL via the `DATABASE_URL` environment variable, e.g. `postgresql://user:password@host:5432/validai`.
- The same models and code run against both; no database-specific SQL is used in v1.

Status values are stored as capitalised strings (e.g. `Draft`, `Not Run`, `Open`, `Pending`) — see each table.

## Tables

### `projects`

A validation project — one system under validation.

| Column | Type | Notes |
|---|---|---|
| `id` | Integer, PK | |
| `name` | String(255) | e.g. "Batch Quality Analytics Dashboard" |
| `description` | Text, nullable | |
| `system_type` | String(255), nullable | e.g. "GAMP Category 5 — custom application" |
| `status` | String(50), default `Draft` | `Draft` / `In Review` / `Approved` / `Rejected` |
| `created_at` | DateTime | Set on creation; no `updated_at` column in v1 |

### `requirements`

A single requirement belonging to a project. `req_id` (e.g. `REQ-001`) is auto-generated per project by the backend.

| Column | Type | Notes |
|---|---|---|
| `id` | Integer, PK | |
| `project_id` | Integer, FK → `projects.id` | |
| `req_id` | String(50) | Human reference, e.g. `REQ-001` |
| `title` | String(500) | |
| `description` | Text, nullable | |
| `category` | String(100), nullable | e.g. `functional` |
| `priority` | String(50), nullable | e.g. `High` |
| `status` | String(50), default `Draft` | `Draft` / `In Review` / `Approved` / `Rejected` |
| `acceptance_criteria` | Text, nullable | |
| `version` | Integer, default `1` | Incremented on update |

### `risks`

A risk linked to a requirement (and thereby to a project). `rps` (risk priority score) is computed by the backend as `severity × probability × detectability`.

| Column | Type | Notes |
|---|---|---|
| `id` | Integer, PK | |
| `project_id` | Integer, FK → `projects.id` | |
| `requirement_id` | Integer, FK → `requirements.id`, nullable | Null for project-level risks |
| `title` | String(500) | |
| `failure_scenario` | Text, nullable | What could go wrong |
| `impact_area` | String(100) | GAMP 5 category: `patient_safety` / `product_quality` / `data_integrity` |
| `severity` | Integer | 1–5 |
| `probability` | Integer | 1–5 |
| `detectability` | Integer | 1–5 |
| `rps` | Integer | `severity × probability × detectability` |
| `mitigation` | Text, nullable | |
| `testing_coverage` | Text, nullable | Which test(s) cover this risk |
| `rationale` | Text, nullable | Why the scores were chosen |
| `status` | String(50), default `Draft` | `Draft` / `Approved` / `Rejected` (per workflow) |

### `test_cases`

A test script / test case linked to a requirement and optionally to a risk. `test_id` (e.g. `TC-001`) is auto-generated per project by the backend.

| Column | Type | Notes |
|---|---|---|
| `id` | Integer, PK | |
| `project_id` | Integer, FK → `projects.id` | |
| `requirement_id` | Integer, FK → `requirements.id`, nullable | Primary requirement under test |
| `risk_id` | Integer, FK → `risks.id`, nullable | Risk this test covers |
| `test_id` | String(50) | e.g. `TC-001` |
| `type` | String(50) | `SIT` / `UAT` / `functional` / `negative` / `boundary` / `data_integrity` / `access_control` |
| `objective` | Text, nullable | |
| `preconditions` | Text, nullable | |
| `test_data` | Text, nullable | |
| `steps` | JSON, nullable | Ordered list of step strings |
| `expected_results` | Text, nullable | |
| `actual_results` | Text, nullable | Filled in on execution |
| `status` | String(50), default `Not Run` | `Not Run` / `Pass` / `Fail` / `Blocked` (execution result) |
| `evidence` | Text, nullable | Execution evidence / notes |
| `reviewer_comments` | Text, nullable | |

### `defects`

A defect raised when a test case fails (or found in review).

| Column | Type | Notes |
|---|---|---|
| `id` | Integer, PK | |
| `project_id` | Integer, FK → `projects.id` | |
| `test_case_id` | Integer, FK → `test_cases.id`, nullable | |
| `title` | String(500) | |
| `description` | Text, nullable | |
| `severity` | String(50), nullable | e.g. `Critical` / `Major` / `Minor` |
| `status` | String(50), default `Open` | `Open` / `In Progress` / `Resolved` / `Closed` |

### `approvals`

A QA approval/rejection decision on a deliverable, referenced generically via `document_type` + `document_id` so one table covers requirements, risks, test cases, and project-level release approvals.

| Column | Type | Notes |
|---|---|---|
| `id` | Integer, PK | |
| `project_id` | Integer, FK → `projects.id` | |
| `document_type` | String(100), nullable | `requirement` / `risk` / `test_case` / `project` |
| `document_id` | String(100), nullable | ID of the deliverable, as a string |
| `status` | String(50), default `Pending` | `Pending` / `Approved` / `Rejected` |
| `role` | String(100), nullable | Role of the reviewer at decision time |
| `reviewer` | String(255), nullable | Name of the reviewer |
| `comments` | Text, nullable | Reviewer comment / reason |

### `audit_logs`

The hash-chained audit trail (see [architecture.md](architecture.md)). Append-only: rows are never updated or deleted by the application.

| Column | Type | Notes |
|---|---|---|
| `id` | Integer, PK | |
| `project_id` | Integer, FK → `projects.id`, nullable | Null for system-level events |
| `actor` | String(255) | User name from `X-User-Name` |
| `role` | String(100) | Role from `X-User-Role` at time of action |
| `action` | String(255) | e.g. `create_project`, `ai_review_requirement`, `approval.granted` |
| `entity_type` | String(100) | e.g. `Project`, `Requirement`, `AIAnalysis` |
| `entity_id` | String(100) | ID of the affected entity, as a string |
| `details` | Text, nullable | Human-readable description of the action |
| `timestamp` | DateTime | When the action happened |
| `prev_hash` | String(64), default `GENESIS` | Hash of the previous entry |
| `hash` | String(64) | SHA-256 of this entry's contents + `prev_hash` |

### `ai_analyses`

Stored AI outputs — one row per AI review/generation, so every AI result is traceable to its model, prompt version, and citations.

| Column | Type | Notes |
|---|---|---|
| `id` | Integer, PK | |
| `project_id` | Integer, FK → `projects.id` | |
| `requirement_id` | Integer, FK → `requirements.id`, nullable | Set for requirement-scoped analyses |
| `kind` | String(100) | `requirements_review` / `risk_assessment` / `test_generation` / `rtm_summary` |
| `model` | String(255) | LLM model name, or `rule-based-fallback-v1` |
| `prompt_version` | String(100) | e.g. `v1` |
| `output` | JSON, nullable | Validated structured output |
| `citations` | JSON, nullable | Knowledge-base citations used |
| `created_at` | DateTime | |

### Knowledge base — not a table

The guidance excerpts used for RAG-style retrieval are **not stored in the database**. They live in a curated JSON file, `backend/app/data/knowledge_base.json` (14 entries in v1), each with `id` (e.g. `KB-001`), `source` (e.g. `GAMP 5`), `topic`, `summary`, and `guidance`. They are served via `GET /api/v1/knowledge` (see [api.md](api.md)).

## Relationships (ER diagram)

```mermaid
erDiagram
    projects ||--o{ requirements : has
    projects ||--o{ risks : has
    projects ||--o{ test_cases : has
    projects ||--o{ defects : has
    projects ||--o{ approvals : has
    projects ||--o{ audit_logs : has
    projects ||--o{ ai_analyses : has
    requirements ||--o{ risks : "assessed by"
    requirements ||--o{ test_cases : "tested by"
    requirements ||--o{ ai_analyses : "reviewed by"
    risks ||--o{ test_cases : "covered by"
    test_cases ||--o{ defects : "raises"
    approvals }o--|| projects : "decides on"
```

- A **project** owns its requirements, risks, test cases, defects, approvals, audit logs, and AI analyses; deleting a project removes its children (`cascade="all, delete-orphan"` on the project relationships).
- A **requirement** may have many risks and many test cases; a test case has one primary requirement and optionally one risk.
- A **defect** optionally links to the failing test case.
- An **approval** references a deliverable generically via (`document_type`, `document_id`).
- **Audit logs** are append-only and hash-chained.
- **AI analyses** record every AI output with model, prompt version, and citations.
- **Knowledge entries** are global (a JSON file, not project-scoped, and not a table).

## SQLite vs PostgreSQL

| Aspect | SQLite (default) | PostgreSQL (`DATABASE_URL`) |
|---|---|---|
| Use | Local dev, demos, single user | Shared deployments, multi-user |
| Setup | None — file created on first run | Set `DATABASE_URL` to a Postgres URL |
| Concurrency | Single writer; fine for a demo | Full multi-user concurrency |
| JSON columns | Stored as TEXT, handled by SQLAlchemy | Native JSON/JSONB via SQLAlchemy |
| Suitability | Not for production multi-user use | Recommended for any shared deployment |

## Migrations note

**v1 has no Alembic migrations.** The schema is created at application startup with SQLAlchemy `create_all` (creating tables that do not exist yet). This is acceptable for a demo, but it means schema changes require either a fresh database or a manual migration. Adding Alembic is a planned future enhancement; until then, treat the SQLite dev database as disposable and re-seed after model changes.
