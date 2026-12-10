# ValidAI — AI-Powered Computerised System Validation (CSV) Platform

ValidAI is an AI-powered Computerised System Validation (CSV) platform for pharmaceutical, biotechnology, and medical-device teams. It helps validation authors, QA reviewers, and administrators produce, review, and trace validation deliverables — requirements, risk assessments, test scripts, and traceability matrices — faster, while keeping a human firmly in control of every approval.

> **Disclaimer:** ValidAI is a **portfolio / demonstration application**. It supports validation work; it does **not certify regulatory compliance** and it is not a certified compliance tool. AI output always requires human review, and AI never independently approves deliverables or authorises release. Regulatory references (GAMP 5, EU GMP Annex 11, FDA 21 CFR Part 11, ALCOA+) are used as design guidance for the demo, not as a claim of compliance.

> **Live demo: https://validai-platform.vercel.app** — fully functional end to end: the frontend (Vercel) talks to the live FastAPI backend at https://validai-backend.vercel.app. Open it and the fictional demo project, requirements, risks, test cases, RTM, and audit trail are all served by the live backend. See [docs/deployment.md](docs/deployment.md) and the "Live demo" section below. Honest limitations (ephemeral serverless database, rule-based AI fallback without an LLM key) are listed under "Known limitations".

## The business problem

Computerised system validation in regulated life sciences is slow, manual, and error-prone:

- Validation documents (URS/FRS, risk assessments, test scripts, traceability matrices) are written by hand, often in disconnected Word/Excel files.
- Traceability between requirements, risks, and tests is maintained manually, so gaps are discovered late — often during audit.
- Risk assessment is inconsistent across authors and projects.
- QA review cycles are long because reviewers must reconstruct traceability and check every deliverable from scratch.
- Audit trails are scattered, making it hard to prove *who did what, when*.

## The solution

ValidAI brings the validation lifecycle into one traceable, AI-assisted workspace:

- Authors draft requirements; AI reviews them for clarity, testability, and completeness against GAMP 5 good practice.
- AI drafts risk assessments (based on GAMP 5 risk categories) and test scripts from approved requirements — every AI suggestion is labelled, explainable, and editable.
- A live Requirements Traceability Matrix (RTM) links requirements → risks → test cases → defects, and flags gaps automatically.
- QA reviewers approve or reject each deliverable with comments; every action is written to a tamper-evident audit trail.
- A compliance dashboard gives QA and management a real-time view of validation coverage and readiness.

Human-in-the-loop by design: AI proposes, humans decide.

## Core features

### 1. AI Requirements Analysis
Paste or write a requirement and ask AI to review it. The review checks clarity, testability, completeness, and ambiguity, returns a structured verdict (pass / needs revision) with specific findings, and cites the relevant guidance from the built-in knowledge base (GAMP 5, EU GMP Annex 11, 21 CFR Part 11, ALCOA+). Reviewers can accept, edit, or discard the AI feedback. If no LLM API key is configured, a clearly labelled rule-based fallback performs the same checks heuristically.

### 2. AI Risk Assessment
Generate a risk assessment for a requirement or a whole project. Each risk is scored for severity, occurrence, and detectability, assigned a GAMP 5 category (e.g. product quality, patient safety, data integrity, regulatory), and given a proposed mitigation and a risk priority. All scores are editable; nothing is final until a human approves it.

### 3. AI Test Script Generator
Generate structured test scripts from approved requirements: test objective, preconditions, step-by-step actions with expected results, and a link back to the originating requirement(s) and risk(s). Scripts are generated as drafts and must be reviewed and approved before execution.

### 4. Intelligent RTM (Requirements Traceability Matrix)
A live matrix linking every requirement to its risks, test cases, defects, and approval status. Gaps (requirements with no test, tests with no requirement, unmitigated high risks) are highlighted. Exportable as CSV for audit packs.

### 5. QA Approval, Audit Trail & Compliance Dashboard
- **QA approval workflow:** each deliverable moves through draft → submitted → approved / rejected, with reviewer comments.
- **Audit trail:** every create, update, approval, and AI generation event is logged with user, role, timestamp, and a hash-chained record (each entry links to the previous entry's hash) so the trail is tamper-evident.
- **Compliance dashboard:** project-level coverage, open risks, test pass rates, and approval status at a glance.

## Workflow

```
Create Project → Requirements → AI Review → Risk Assessment
    → Test Scripts → QA Review → Test Execution
    → RTM → Validation Summary → Human Release Approval
```

1. **Create Project** — define the system under validation (the demo project is a fictional pharmaceutical batch quality analytics dashboard).
2. **Requirements** — authors write functional / non-functional requirements.
3. **AI Review** — AI reviews each requirement for quality and completeness.
4. **Risk Assessment** — AI drafts risks; humans score, mitigate, and approve.
5. **Test Scripts** — AI generates draft test cases from approved requirements.
6. **QA Review** — QA reviewers approve or reject each deliverable.
7. **Test Execution** — test cases are executed and results recorded (pass / fail), with defects raised on failure.
8. **RTM** — the matrix is checked for full coverage before sign-off.
9. **Validation Summary** — a summary of coverage, risks, test results, and open items.
10. **Human Release Approval** — a named human approver authorises release. AI never does this step.

## Tech stack

| Layer | Technology |
|---|---|
| Frontend | React (Vite) + TypeScript + Tailwind CSS |
| Backend | Python 3.12, FastAPI, SQLAlchemy |
| Database | SQLite by default; PostgreSQL via `DATABASE_URL` |
| AI | LLM API (OpenAI-compatible) when a key is set; clearly labelled rule-based fallback otherwise |
| Testing | pytest (backend), `npm run build` type-checks the frontend |
| CI/CD | GitHub Actions (`.github/workflows/ci.yml`) |
| Deployment | Vercel — frontend project `validai-platform` + backend project `validai-backend` (see [docs/deployment.md](docs/deployment.md)) |

## System architecture

```mermaid
flowchart TB
    User["User (Author / QA Reviewer / Administrator)"]
    FE["Frontend — React + Vite + TypeScript + Tailwind\n(Vercel)"]
    API["Backend — FastAPI (Python 3.12)\nREST API /api/v1"]
    DB[("Database — SQLite (default)\nor PostgreSQL via DATABASE_URL")]
    LLM["LLM API (OpenAI-compatible)\nused only when a key is set"]
    KB["Knowledge base\nGAMP 5 / Annex 11 / 21 CFR Part 11 / ALCOA+\nguidance excerpts with citations"]
    Audit["Audit trail — hash-chained log"]

    User --> FE
    FE --> API
    API --> DB
    API --> Audit
    API --> LLM
    API --> KB
```

- The frontend is a single-page app that talks to the backend only through the REST API; it holds no business logic of its own.
- The backend owns validation rules, RBAC checks, AI orchestration, and audit logging.
- AI calls are made server-side only, so API keys never reach the browser.
- The knowledge base is a curated set of guidance excerpts stored with the backend; RAG-style retrieval selects the relevant excerpts for each AI request and returns their citations alongside the answer.
- Every mutating action writes an audit entry; entries are hash-chained (see [docs/architecture.md](docs/architecture.md)).

Full detail: [docs/architecture.md](docs/architecture.md) · API: [docs/api.md](docs/api.md) · Database: [docs/database.md](docs/database.md) · Deployment: [docs/deployment.md](docs/deployment.md)

## Installation

### Prerequisites

- Python **3.12**
- Node.js **24** (and npm)
- Git

### Backend

```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

The API is then available at `http://localhost:8000`, with interactive docs at `http://localhost:8000/docs`.

### Frontend

```bash
cd frontend
npm install
npm run dev
```

The app is then available at `http://localhost:5173` (Vite default) and talks to the backend via `VITE_API_URL`.

### Seed the demo project

Seed the fictional demo project (a pharmaceutical batch quality analytics dashboard — all data is fictional) with either:

```bash
# Option A: HTTP endpoint (backend running)
curl -X POST http://localhost:8000/api/v1/seed/demo

# Option B: script
cd backend
python scripts/seed_demo.py
```

## Environment variables

| Variable | Required | Default | Description |
|---|---|---|---|
| `DATABASE_URL` | No | `sqlite:///./validai.db` | SQLAlchemy database URL. Set to a PostgreSQL URL (e.g. `postgresql://user:password@host:5432/validai`) for multi-user / production use. |
| `OPENAI_API_KEY` | No | — (empty) | OpenAI API key. Optional — without it the rule-based fallback is used and labelled as such. |
| `LLM_API_KEY` | No | — (empty) | Alternative / generic LLM API key if a non-OpenAI provider is used. Optional. |
| `LLM_MODEL` | No | `gpt-4o-mini` | LLM model used for AI features. |
| `VITE_API_URL` | No | `http://localhost:8000` | Frontend: base URL of the backend API. Set to the deployed backend URL in hosting. |

Copy `.env.example` to `.env` and fill in the values you need. **Never commit a real `.env` file or a real API key** — `.env` is git-ignored.

## API documentation

Summary of the REST API (base path `/api/v1`):

| Area | Highlights |
|---|---|
| Health | `GET /health` |
| Projects | `GET/POST /projects`, `GET/PATCH /projects/{id}` (no delete endpoint in v1) |
| Requirements | CRUD + `POST /projects/{id}/requirements/{id}/ai-review` |
| Risks | CRUD + `POST /projects/{id}/risks/generate` |
| Test cases | CRUD + `POST /projects/{id}/test-cases/generate` |
| RTM | `GET /projects/{id}/rtm`, `GET /projects/{id}/rtm/export?format=csv` |
| Defects | CRUD |
| Approvals | CRUD (QA approve / reject with comments) |
| Audit | `GET /projects/{id}/audit` |
| Dashboard | `GET /projects/{id}/dashboard` |
| Knowledge | `GET /knowledge` |
| Seed | `POST /seed/demo` |

Requests carry `X-User-Role` and `X-User-Name` headers (header-based demo roles — there is no real authentication in v1). See the full reference with request/response examples in [docs/api.md](docs/api.md).

## Testing

```bash
# Backend tests
cd backend
pytest -v

# Frontend build (type-check + production build)
cd frontend
npm run build
```

### Test results

Verified 2026-12-09 (see [TEST_REPORT.md](TEST_REPORT.md) for the full record):

- **Backend pytest: 16 passed, 0 failed** (`cd backend && python -m pytest -q`, 35.81s; one harmless Starlette deprecation warning).
- **Frontend build: PASS** (`cd frontend && npm run build`, 49 modules, 3.40s).
- **Live smoke test (fresh SQLite DB):** `GET /health` OK; demo project seeded; dashboard showed 100% requirements coverage, test results Pass 3 / Fail 1 / Not Run 6, release readiness "Not ready" with gaps listed; RTM CSV export returned real rows; AI review returned model `rule-based-fallback-v1` (no LLM key set, so the labelled fallback was used).
- **Live end-to-end verification 2026-12-10:** demo project present on 8/8 repeated `GET /api/v1/projects` calls against https://validai-backend.vercel.app; dashboard coverage 100.0% (requirements 8 / risks 6 / test cases 10 / defects 2); knowledge base 14 entries; RTM 8 rows, 8 covered; RTM CSV export HTTP 200; AI review returned model `rule-based-fallback-v1`, `fallback: true`, 1 finding, 3 citations; audit trail 2 entries on the fresh instance. Backend pytest re-run after the deployment fix: **16 passed, 0 failed** (35.28s). Frontend build re-run: **PASS** (49 modules, built in 2.06s). Full record in [TEST_REPORT.md](TEST_REPORT.md).
- Not verified live: LLM mode (no API key available) and Playwright end-to-end tests (no Playwright suite in the repo).

## Screenshots

Screenshots to be added after deployment.

## Live demo

- **Frontend:** https://validai-platform.vercel.app
- **Backend API:** https://validai-backend.vercel.app (`GET /health` → `{"status": "ok", "service": "validai-backend"}`)

The live demo is fully functional end to end: the frontend is configured with `VITE_API_URL=https://validai-backend.vercel.app`, so it talks to the live FastAPI backend. The fictional demo project (pharmaceutical batch quality analytics dashboard) is auto-seeded on the backend, and you can browse its requirements, risks, test cases, RTM, dashboard, and audit trail, and try the AI review / risk / test generation (rule-based fallback, clearly labelled — no LLM key is set).

Deployment details (two Vercel projects, CORS, the ephemeral-database limitation, and manual steps still needed) are in [docs/deployment.md](docs/deployment.md). Live verification numbers are in [TEST_REPORT.md](TEST_REPORT.md).

## Future enhancements

- Real authentication and authorisation (e.g. Supabase Auth) to replace header-based demo roles.
- Alembic database migrations (v1 creates the schema with SQLAlchemy `create_all`).
- Full RAG over a larger, versioned regulatory knowledge base (pgvector).
- PDF export of the validation summary and RTM (v1 exports CSV + print-to-PDF from the browser).
- Test execution evidence attachments and electronic signatures (21 CFR Part 11 style).
- Multi-project dashboards and role-based notifications.
- Expanded LLM provider support and prompt-version management UI.

## Known limitations

- **Live backend database is ephemeral.** The deployed backend runs on Vercel serverless functions with SQLite in `/tmp`, so user-created data does not survive cold starts or redeploys — only the fictional demo project is auto-seeded back. A hosted PostgreSQL `DATABASE_URL` is needed for durable data (not provisioned yet). See [docs/deployment.md](docs/deployment.md).
- **No LLM key = rule-based fallback.** Without `OPENAI_API_KEY` / `LLM_API_KEY`, AI features run a clearly labelled rule-based fallback. It is deterministic and useful, but it is not an LLM.
- **SQLite default is not for production multi-user use.** Use PostgreSQL via `DATABASE_URL` for shared deployments.
- **No real authentication.** Roles are header-based demo roles (`X-User-Role` / `X-User-Name`); do not expose a deployment publicly without adding real auth.
- **Exports are CSV + print-to-PDF.** There is no server-side PDF generator in v1.
- **AI output requires human review.** AI drafts are never treated as approved deliverables.

## Licence

MIT — see [LICENSE](LICENSE). Copyright © 2026 Varsha Chandrashekar Balaji (cbvarsha).

## Repository

https://github.com/cbvarsha/validai-platform
