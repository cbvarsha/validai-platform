# ValidAI — System Architecture

> Status: design documentation for v1. Deployment is **pending — Vercel is not connected yet**, so there is no live URL. The demo data is fictional (a pharmaceutical batch quality analytics dashboard).

## Overview

ValidAI is a two-tier web application: a React single-page frontend and a Python FastAPI backend, backed by SQLite by default (PostgreSQL via `DATABASE_URL`). AI features call an LLM API server-side when a key is configured; otherwise a clearly labelled rule-based fallback runs instead.

## Component diagram

```mermaid
flowchart TB
    subgraph Client["Browser"]
        UI["Frontend — React + Vite + TypeScript + Tailwind\nPages: Projects, Requirements, Risks,\nTest Cases, RTM, Dashboard, Audit Trail"]
    end

    subgraph Backend["Backend host — FastAPI (Python 3.12)"]
        Router["API routers — /api/v1\nprojects, requirements, risks,\ntest-cases, rtm, defects,\napprovals, audit, dashboard,\nknowledge, seed"]
        Services["Services\nAI service, RTM service,\naudit service, RBAC checks"]
        ORM["SQLAlchemy models\ncreate_all schema (v1)"]
        KB["Knowledge base\ncurated guidance excerpts\n(GAMP 5, Annex 11, 21 CFR Part 11, ALCOA+)"]
    end

    subgraph Data["Data"]
        DB[("SQLite (default)\nor PostgreSQL via DATABASE_URL")]
    end

    subgraph AI["AI providers"]
        LLM["LLM API (OpenAI-compatible)\nmodel: LLM_MODEL, default gpt-4o-mini"]
        Fallback["Rule-based fallback\n(deterministic, labelled as such)"]
    end

    UI --> Router
    Router --> Services
    Services --> ORM
    Services --> KB
    ORM --> DB
    Services --> LLM
    Services --> Fallback
```

## Components

| Component | Responsibility |
|---|---|
| Frontend (React/Vite/TS/Tailwind) | All user interaction: project workspace, requirement editor, AI review display, risk/test-case tables, RTM view, dashboard, audit trail. Talks to the backend only via the REST API. Holds no business logic and no secrets. |
| FastAPI backend | REST API, request validation (Pydantic), RBAC enforcement, AI orchestration, audit logging, RTM computation, CSV export. |
| SQLAlchemy models | One model per entity (project, requirement, risk, test case, defect, approval, audit entry, knowledge excerpt). Schema created with `create_all` in v1 (see [database.md](database.md)). |
| Knowledge base | Curated excerpts of validation guidance (GAMP 5, EU GMP Annex 11, FDA 21 CFR Part 11, ALCOA+) stored as a JSON file with the backend (`backend/app/data/knowledge_base.json`, 14 entries in v1), each with a source citation. Used for RAG-style retrieval. |
| Audit service | Appends a hash-chained entry for every mutating action (table `audit_logs`). |

## Data flow

### 1. Normal CRUD flow

```
User action (frontend)
  → REST request with X-User-Role / X-User-Name headers
  → FastAPI router validates the payload (Pydantic)
  → RBAC check for the caller's role
  → Service writes the row via SQLAlchemy
  → Audit service appends a hash-chained audit entry
  → JSON response
```

### 2. AI review / generation flow

```
User requests AI review or generation
  → Backend retrieves the relevant knowledge-base excerpts
     (keyword retrieval over the curated excerpts in v1)
  → Builds a structured prompt (system prompt + excerpts + input data)
  → If OPENAI_API_KEY / LLM_API_KEY is set:
       calls the LLM API, requesting structured JSON
       (response is validated against a Pydantic schema;
        a malformed response falls back to the rule-based path
        and is flagged as such)
    Else:
       runs the rule-based fallback and labels the result
       (`model: "rule-based-fallback-v1"`, with `output.fallback: true`)
  → Result is stored as an `ai_analyses` row (and, for generated risks/test cases, as `Draft` rows), never as an approved deliverable
  → Frontend shows the result with its source label and citations
  → A human reviews, edits, and approves (or discards) it
```

### 3. RTM flow

```
GET /projects/{id}/rtm
  → Backend joins requirements → risks → test cases → defects
  → Computes coverage per requirement and flags gaps
     (requirement with no test case, test case with no
      requirement, high risk with no mitigation/test)
  → Returns the matrix as JSON; /rtm/export?format=csv
     returns the same data as a CSV download
```

## AI / RAG design

- **Knowledge base:** a small, curated set of guidance excerpts (GAMP 5 risk categories and good practice, Annex 11 / Part 11 record-keeping principles, ALCOA+ data-integrity attributes), stored as a JSON file (`backend/app/data/knowledge_base.json`, 14 entries in v1), each with a source citation. It is reference material for the demo, not a legal text.
- **Retrieval:** keyword-based retrieval over the excerpts in v1 (a small corpus — no vector store in v1). Planned: pgvector embeddings for a larger, versioned knowledge base.
- **Structured JSON:** AI endpoints ask the LLM for a fixed JSON shape and validate it against a Pydantic schema before storing anything. The raw model output is not trusted.
- **Prompt versioning:** prompts live in the backend AI service with a version identifier (`v1` in the current implementation) recorded on each AI-generated record (`ai_analyses.prompt_version`), so an output can always be traced to the prompt that produced it.
- **Explainability:** every AI result carries its source label (`model` is the LLM model name, or `rule-based-fallback-v1`), the citations used, and — for risk scores — the reasoning the model gave. The UI shows all of this next to the result.
- **Human-in-the-loop:** AI output is always a draft. Approval, release, and any regulatory judgement are human actions, recorded in the audit trail under the approver's name.
- **Fallback:** when no LLM key is configured, or the LLM call fails or returns invalid JSON, the rule-based fallback runs and the result is labelled as such (`model: "rule-based-fallback-v1"`, with `output.fallback: true` and a `fallback_reason`) in both the API response and the UI. The fallback never pretends to be an LLM.

## RBAC (role-based access control)

Roles in v1 are header-based demo roles — **there is no real authentication in v1**. The frontend sends `X-User-Role` and `X-User-Name` headers; the backend enforces the rules below. Do not expose a deployment publicly without adding real auth (planned: Supabase Auth).

| Role | Can do |
|---|---|
| Author | Create/edit projects, requirements, risks, test cases, defects; request AI reviews/generations; submit deliverables for review. |
| QA Reviewer | Everything an Author can do, plus approve/reject deliverables and release approvals. |
| Administrator | Everything a QA Reviewer can do, plus manage the knowledge base and seed/demo data. |

Enforcement is server-side: endpoints that change approval state return `403 Forbidden` for roles that may not perform them. The frontend also hides actions by role, but the backend check is the authoritative one.

## Audit hash chain

Every mutating action (create, update, delete, AI generation, approval, rejection, test-result recording) appends an entry to the audit log with:

- `id`, `project_id`, `actor` (name), `role`, `action`, `entity_type`, `entity_id` (as a string), `details` (human-readable text), `timestamp`
- `prev_hash` — the hash of the previous audit entry (`"GENESIS"` for the first)
- `hash` — a SHA-256 hash of the entry's contents plus `prev_hash`

Because each entry commits to the previous one, tampering with (or deleting) an earlier entry breaks the chain and is detectable by recomputing the hashes. The chain is verified by walking the entries in order; verification is a read-only operation exposed through the audit endpoint data.

## Database design summary

One table per core entity: `projects`, `requirements`, `risks`, `test_cases`, `defects`, `approvals`, `audit_logs`, `ai_analyses`. Relationships are by foreign key (`project_id` on every project-scoped table; `requirement_id` linking risks/test cases to requirements; `risk_id` linking test cases to risks; `test_case_id` linking defects to test cases). Full schema, columns, and an ER diagram are in [database.md](database.md).

## Deployment architecture

```mermaid
flowchart LR
    Dev["Developer"] --> GH["GitHub — cbvarsha/validai-platform\n(main branch)"]
    GH --> CI["GitHub Actions CI\npytest + frontend build"]
    GH --> Vercel["Vercel — frontend\n(root directory: frontend)"]
    BE["Backend host\n(Render / Railway / Fly.io — TBD)"]
    Vercel --> BE
    BE --> PG[("PostgreSQL\nvia DATABASE_URL")]
```

- **Frontend:** deployed on Vercel from the `frontend/` directory (see [deployment.md](deployment.md)). `VITE_API_URL` is set in the Vercel project to the deployed backend URL.
- **Backend:** hosted separately (Render, Railway, or Fly.io — to be decided at deployment time). It is a standard FastAPI app served by Uvicorn; the only deployment requirements are Python 3.12, the environment variables in `.env.example`, and a reachable database.
- **Database:** PostgreSQL in any shared deployment (SQLite is the local default only).
- **CI:** GitHub Actions runs backend tests and the frontend build on every push/PR to `main` (`.github/workflows/ci.yml`). CI does not deploy in v1.

## Security notes

- **Never commit secrets.** API keys live only in environment variables (locally in `.env`, which is git-ignored; in hosting dashboards as encrypted env vars). `.env.example` contains placeholders only.
- **Keys are server-side only.** The frontend never sees `OPENAI_API_KEY` / `LLM_API_KEY`; all LLM calls happen in the backend.
- **Header-based roles are demo-only.** They are convenient for a portfolio demo and must be replaced by real authentication before any deployment holding real data.
- **No PII in demo data.** The seeded demo project uses fictional pharmaceutical data; no real company, product, or patient data is included.
- **Dependencies:** keep `requirements.txt` and `package.json` pinned and review Dependabot / audit findings before deploying.
