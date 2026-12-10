# ValidAI — Backend

FastAPI backend for ValidAI, an AI-powered Computerised System Validation (CSV)
platform for pharma/biotech/medical devices. References GAMP 5, EU GMP Annex 11,
FDA 21 CFR Part 11 and ALCOA+.

## Stack

- Python 3.12, FastAPI, SQLAlchemy, Pydantic v2, pytest
- SQLite by default (`validai.db` in this directory); set `DATABASE_URL` to use
  Postgres, e.g. `DATABASE_URL=postgresql+psycopg2://user:pass@host:5432/validai`
- No external services required: with no LLM key set, the AI service uses a
  clearly labelled rule-based fallback (`rule-based-fallback-v1`) that performs
  real heuristic analysis of the input text.

## Run

```bash
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

With `DATABASE_URL` unset the backend uses the SQLite file `validai.db`.
API docs: http://localhost:8000/docs — health: `GET /health`.

## Seed the demo project

```bash
curl -X POST http://localhost:8000/api/v1/seed/demo
# or
python scripts/seed_demo.py
```

Idempotent — creates the fictional "Batch Quality Analytics Dashboard — Demo"
project (8 requirements, 6 risks, 10 test cases, 2 defects, 2 approvals) only
if it does not already exist.

## API (base `/api/v1`)

| Method | Path | Notes |
|---|---|---|
| GET | `/health` | Liveness |
| GET/POST | `/api/v1/projects` | |
| GET/PATCH | `/api/v1/projects/{id}` | Approving needs QA Reviewer/Administrator |
| GET/POST | `/api/v1/projects/{pid}/requirements` | |
| GET/PATCH/DELETE | `/api/v1/requirements/{id}` | Delete needs Administrator |
| POST | `/api/v1/projects/{pid}/requirements/{rid}/ai-review` | Stores an `AIAnalysis` |
| GET/POST | `/api/v1/projects/{pid}/risks` | |
| PATCH | `/api/v1/risks/{id}` | Approve/reject needs QA Reviewer/Administrator |
| POST | `/api/v1/projects/{pid}/risks/generate` | Generate risks from requirements |
| GET/POST | `/api/v1/projects/{pid}/test-cases` | |
| PATCH | `/api/v1/test-cases/{id}` | Recording Pass/Fail needs QA Reviewer/Administrator |
| POST | `/api/v1/projects/{pid}/test-cases/generate` | Generate tests from approved requirements + risks |
| GET | `/api/v1/projects/{pid}/rtm` | Traceability matrix |
| GET | `/api/v1/projects/{pid}/rtm/export?format=csv` | CSV download |
| GET/POST | `/api/v1/projects/{pid}/defects` | |
| PATCH | `/api/v1/defects/{id}` | |
| GET/POST | `/api/v1/projects/{pid}/approvals` | |
| PATCH | `/api/v1/approvals/{id}` | Approve/reject needs QA Reviewer/Administrator |
| GET | `/api/v1/projects/{pid}/audit` | Append-only log with SHA-256 hash chain |
| GET | `/api/v1/projects/{pid}/audit/verify` | Verifies the hash chain |
| GET | `/api/v1/projects/{pid}/dashboard` | Coverage, RPS bands, pass/fail, release readiness + gaps |
| GET | `/api/v1/knowledge` | RAG knowledge base (`?source=`, `?q=`) |
| POST | `/api/v1/seed/demo` | Idempotent demo seed |

## Auth / RBAC

Role comes from headers `X-User-Role` (`Author` | `QA Reviewer` |
`Administrator`, default `Author`) and `X-User-Name` (default `demo-user`).
Only QA Reviewer or Administrator may approve/reject risks, test cases
(Pass/Fail), approvals, or change a project status to Approved. Only
Administrator may delete requirements. Violations return 403. Every mutating
endpoint appends an `AuditLog` entry.

## AI service (`app/services/ai_service.py`)

- If `OPENAI_API_KEY` or `LLM_API_KEY` is set, the service calls an
  OpenAI-compatible chat completions API (`LLM_BASE_URL`, default
  `https://api.openai.com/v1/chat/completions`; model from `LLM_MODEL`,
  default `gpt-4o-mini`) requesting structured JSON, validates it against a
  Pydantic schema, and logs model + prompt version in `AIAnalysis`. API errors
  fall back gracefully and are marked as fallback.
- Otherwise the rule-based fallback analyses the actual input text:
  ambiguity words (`user-friendly`, `fast`, `adequate`, `as needed`, `etc`,
  `robust`, …), missing acceptance criteria, duplicate/conflict detection by
  token-overlap similarity, GxP/data-integrity keyword flags, suggested
  improved wording and measurable acceptance criteria. Risk generation scores
  severity/probability/detectability with documented heuristic rules
  (`app/services/risk_engine.py`, RPS = S × P × D). Test generation derives
  steps from the requirement text and type.
- RAG: `app/data/knowledge_base.json` (14 entries across GAMP 5, EU GMP
  Annex 11, FDA 21 CFR Part 11, ALCOA+). Retrieval is keyword-overlap scoring,
  top 3 snippets cited in AI outputs. Only these entries are ever cited —
  clause numbers are never fabricated. Every AI output carries a disclaimer
  that AI recommendations require human review and do not certify compliance.

## Tests

```bash
cd backend
pytest -v
```

Tests use `TestClient` against an isolated SQLite file (`tests/test_validai.db`,
created and removed by the fixtures) and cover health, CRUD, the AI-review
fallback, RPS math, RBAC 403s, the audit hash chain, RTM, CSV export, the
dashboard, the idempotent seed and AI generation.
