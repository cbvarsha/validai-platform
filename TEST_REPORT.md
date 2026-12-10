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

## Notes

- No LLM API key was set during testing, so all AI outputs in this run came from the clearly labelled rule-based fallback (`rule-based-fallback-v1`), not an LLM. LLM mode is untested live (no key available).
- Playwright end-to-end tests were not run (no Playwright suite in the repo; noted as a future enhancement).
- Frontend ↔ backend end-to-end in a browser was not verified; frontend was verified by production build + dev-server serving only.
