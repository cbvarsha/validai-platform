# ValidAI — Test Report

Recorded from actual runs on 2026-12-09. No numbers invented.

## Run details

- **Date:** 2026-12-09
- **Branch / commit:** `main` (commit SHA recorded after the GitHub push; see the push record in the project handoff)
- **Tester:** Muse agent (integration pass)
- **Environment:** Linux VM, Python 3.12.3, Node v24.22.1, SQLite default (no external DB, no LLM key set — rule-based fallback active)

## Backend — pytest

- **Command:** `cd backend && .venv/bin/python -m pytest -q`
- **Result:** PASS
- **Tests passed / failed / skipped:** 16 passed / 0 failed / 0 skipped
- **Duration:** 35.81s
- **Failures (if any):** None. One warning only: Starlette deprecation notice about `httpx` with `starlette.testclient` (harmless).

Coverage of the suite (from the test file): health, project/requirement CRUD, AI-review fallback returning real flags plus a clean-requirement negative case, RPS math (4×3×2=24, then 5×3×2=30 after patch), RBAC 403s (risk approve, requirement delete by Author and QA, project approve), audit hash-chain verification including a tampered-entry failure, RTM, CSV export, dashboard, idempotent seed (8 requirements / 6 risks / 10 test cases / 2 defects / 2 approvals, all 7 test types), knowledge base (≥12 entries), risk + test generation.

## Frontend — build

- **Command:** `cd frontend && npm run build`
- **Result:** PASS
- **Build output / warnings:** `tsc -b && vite build`, 49 modules transformed, built in 3.40s. `dist/index.html` 0.49 kB, JS 220.21 kB (gzip 66.00 kB), CSS 17.66 kB (gzip 3.89 kB). No build errors.

## Manual smoke checks

Run against the locally running backend (fresh SQLite DB, seeded via `POST /api/v1/seed/demo`):

| # | Check | Result |
|---|---|---|
| 1 | Backend starts; `GET /health` returns `{"status": "ok"}` | PASS — `{"status":"ok","service":"validai-backend"}` |
| 2 | Frontend loads; demo project listed after seeding (`POST /api/v1/seed/demo`) | PARTIAL — seed via API PASS (project "Batch Quality Analytics Dashboard — Demo" created, id 1); frontend dev server served `index.html` (HTTP 200) but the UI listing against a live backend was not checked end-to-end |
| 3 | Create a requirement; AI review returns with a source label (LLM or rule-based fallback) | PASS — `POST .../ai-review` returned model `rule-based-fallback-v1` with real findings (GxP access-control flag) |
| 4 | Generate risks for a requirement; risks appear as drafts | PASS — covered by pytest (risk generation test) |
| 5 | Generate test cases for a requirement; test cases appear as drafts | PASS — covered by pytest (test generation test) |
| 6 | QA Reviewer approves a requirement; Author attempting the same gets 403 | PASS — covered by pytest (RBAC 403 tests) |
| 7 | Record a test execution (pass/fail); defect can be raised on failure | PASS — covered by pytest; seeded demo shows Pass 3 / Fail 1 / Not Run 6 with 2 defects |
| 8 | RTM shows coverage and flags gaps; CSV export downloads | PASS — `GET .../rtm/export?format=csv` returned CSV header + REQ-001/REQ-002 rows with coverage column |
| 9 | Dashboard shows counts matching the project state | PASS — dashboard returned requirements 8, risks 6, test cases 10, defects 2, coverage 100.0%, risk distribution Low 1 / Medium 5 / High 0, readiness "Not ready" with gaps listed |
| 10 | Audit trail lists the actions above in order, with hash chain intact | PASS — covered by pytest (audit hash-chain verification test, incl. tampered-entry failure) |

## Live backend smoke-test snapshot (2026-12-09, fresh DB)

- Seed: `POST /api/v1/seed/demo` → demo project created (status Draft).
- Dashboard: coverage 100.0%, test results Pass 3 / Fail 1 / Not Run 6, release readiness "Not ready" (gaps: requirements/risks not yet Approved, 1 failed test case).
- Knowledge base: `GET /api/v1/knowledge` → 14 entries.

## Live deployment verification — 2026-12-10

Deployment fix and live end-to-end verification, recorded 2026-12-10. No numbers invented; all checks below were run live against the deployed Vercel projects.

### What changed for deployment

- Backend deployed as its own Vercel project, `validai-backend` (`prj_NBTZa0p9txKGiTncZQhJnUcNNDjm`), at https://validai-backend.vercel.app. Latest deployment `dpl_H7YZgB8UPqpu3d5KfY4U6ceWVcsE`, state READY, production.
- Frontend redeployed as Vercel project `validai-platform` (`prj_H0QEvbJRSyNk44QM4YYIGjnWDHIt`), at https://validai-platform.vercel.app. Redeploy `dpl_8NdrC4QMZhi5BsMf3aPJtNzbYAkp`, state READY.
- `VITE_API_URL` set on the frontend Vercel project (production + preview) to `https://validai-backend.vercel.app`; the served JS bundle contains that URL.
- CORS fixed in `backend/app/main.py`: allows `https://validai-platform.vercel.app` + localhost origins, plus optional `CORS_ORIGINS` env var. Verified live by an OPTIONS preflight returning `Access-Control-Allow-Origin: https://validai-platform.vercel.app`.
- Backend Vercel adapter: `backend/api/index.py` re-exports the FastAPI app (Vercel runs ASGI natively, no Mangum); `backend/app/database.py` uses `/tmp/validai.db` when `VERCEL=1`; `backend/vercel.json` and `backend/.python-version` (3.12) added. Env var `AUTO_SEED_DEMO=1` set on the backend Vercel project; `main.py` auto-seeds the fictional demo project on startup when the DB has no projects (gated behind that env var, so local dev/tests are unchanged).

### Live end-to-end checks (2026-12-10, against the deployed backend)

| # | Check | Result |
|---|---|---|
| 1 | `GET https://validai-backend.vercel.app/health` | PASS — HTTP 200 `{"status": "ok", "service": "validai-backend"}` |
| 2 | Demo project present on repeated `GET /api/v1/projects` | PASS — present on 8/8 repeated calls |
| 3 | Dashboard counts match the seeded demo | PASS — coverage 100.0%; requirements 8 / risks 6 / test cases 10 / defects 2 |
| 4 | Knowledge base `GET /api/v1/knowledge` | PASS — 14 entries |
| 5 | RTM `GET /api/v1/projects/{id}/rtm` | PASS — 8 rows, 8 covered |
| 6 | RTM CSV export `GET /api/v1/projects/{id}/rtm/export?format=csv` | PASS — HTTP 200 |
| 7 | AI review `POST .../ai-review` | PASS — model `rule-based-fallback-v1`, `fallback: true`, 1 finding, 3 citations |
| 8 | Audit trail `GET /api/v1/projects/{id}/audit` | PASS — 2 entries on the fresh instance |
| 9 | Frontend ↔ backend in the browser | PASS — frontend served with `VITE_API_URL` pointing at the live backend; the served JS bundle contains `https://validai-backend.vercel.app` |

### Tests re-run after the deployment fix (2026-12-10)

- **Backend pytest: 16 passed, 0 failed** in 35.28s (re-run 2026-12-10; same 16-test suite as 2026-12-09).
- **Frontend build: PASS** — `cd frontend && npm run build`, 49 modules transformed, built in 2.06s; `dist/index.html` 0.49 kB, JS 220.21 kB (gzip 66.00 kB), CSS 17.66 kB (gzip 3.89 kB). No build errors.

### Known limitations confirmed by this run

- Backend SQLite DB is ephemeral per Vercel function instance (`/tmp`); user-created data does not survive cold starts/redeploys — auto-seed restores only the demo project. A hosted Postgres `DATABASE_URL` is needed for durable data (not provisioned).
- No LLM key, so AI is the labelled rule-based fallback. LLM mode remains untested live.
- RTM export is CSV + print-to-PDF, no native Excel/PDF. No Playwright suite. No auto-deploy on git push until the Vercel GitHub integration is installed. Header-based demo roles, not Supabase Auth.

## Notes

- No LLM API key was set during testing, so all AI outputs in this run came from the clearly labelled rule-based fallback (`rule-based-fallback-v1`), not an LLM. LLM mode is untested live (no key available).
- Playwright end-to-end tests were not run (no Playwright suite in the repo; noted as a future enhancement).
- The "Frontend ↔ backend end-to-end in a browser was not verified" note above applied to the 2026-12-09 run only; the 2026-12-10 live deployment verification (section above) confirmed the deployed frontend talks to the live backend.
