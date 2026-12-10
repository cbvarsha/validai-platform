# ValidAI — Deployment Guide

> **Live deployment — verified 2026-12-10.** The frontend and backend are both deployed on Vercel and the live demo works end to end (the frontend talks to the live backend). See "Live deployment" below for the real URLs and project details.

## Live deployment

| Part | Vercel project | Live URL | Notes |
|---|---|---|---|
| Frontend | `validai-platform` (`prj_H0QEvbJRSyNk44QM4YYIGjnWDHIt`) | https://validai-platform.vercel.app | React + Vite app, root directory `frontend`, Vite preset |
| Backend | `validai-backend` (`prj_NBTZa0p9txKGiTncZQhJnUcNNDjm`) | https://validai-backend.vercel.app | FastAPI app, root directory `backend`, FastAPI preset |

- Latest verified deployments (2026-12-10): frontend redeploy `dpl_8NdrC4QMZhi5BsMf3aPJtNzbYAkp` (state READY, production); backend deployment `dpl_H7YZgB8UPqpu3d5KfY4U6ceWVcsE` (state READY, production).
- Health check: `GET https://validai-backend.vercel.app/health` returns HTTP 200 `{"status": "ok", "service": "validai-backend"}`.
- The frontend is configured with `VITE_API_URL=https://validai-backend.vercel.app` (production + preview environments on the `validai-platform` Vercel project), and the served JavaScript bundle contains that URL — the live app calls the live backend, not localhost.
- CORS: `backend/app/main.py` allows `https://validai-platform.vercel.app` plus `localhost`/`127.0.0.1` origins, with extra origins via the optional `CORS_ORIGINS` env var (comma-separated). Verified live by an OPTIONS preflight returning `Access-Control-Allow-Origin: https://validai-platform.vercel.app`.

## How the backend is deployed on Vercel

The backend is a **separate Vercel project** from the frontend (two projects, one repo):

- **Root directory:** `backend`
- **Framework preset:** FastAPI (Vercel detects it from `fastapi` in `backend/requirements.txt` and runs the ASGI app natively — no adapter such as Mangum is used or needed).
- **Entrypoint:** `backend/api/index.py` re-exports the FastAPI app (`from app.main import app`). `backend/vercel.json` sets the function config (`maxDuration: 60`, excludes tests/scripts/`__pycache__`/local DB files).
- **Python runtime:** pinned with `backend/.python-version` (`3.12`).
- **Database on Vercel:** SQLite in `/tmp`. Vercel serverless functions have an ephemeral, read-only filesystem except `/tmp`, so `backend/app/database.py` uses `/tmp/validai.db` when `VERCEL=1` is set (Vercel sets it automatically) and no `DATABASE_URL` is provided. `DATABASE_URL` always wins when set.
- **Demo auto-seed:** env var `AUTO_SEED_DEMO=1` is set on the backend Vercel project. On startup, `main.py` seeds the fictional demo project when the database has no projects (idempotent; gated behind that env var, so local dev and tests are unchanged). This exists because the `/tmp` database is ephemeral — see "Known limitation: ephemeral database" below.

## Live verification (2026-12-10)

End-to-end checks run against the live deployment on 2026-12-10 (full record in [TEST_REPORT.md](../TEST_REPORT.md)):

- Demo project present on 8/8 repeated `GET /api/v1/projects` calls.
- Dashboard: coverage 100.0%; requirements 8 / risks 6 / test cases 10 / defects 2.
- Knowledge base: 14 entries. RTM: 8 rows, 8 covered. RTM CSV export: HTTP 200.
- AI review `POST` returns model `rule-based-fallback-v1`, `fallback: true`, 1 finding, 3 citations.
- Audit trail: 2 entries on the fresh instance.
- Backend pytest after the fix: 16 passed, 0 failed (35.28s). Frontend production build: PASS.

## Known limitation: ephemeral database

The live backend's SQLite database lives in `/tmp` on a serverless function instance, so **it does not survive cold starts or redeploys**. User-created data (new projects, requirements, approvals) will be lost when the instance is recycled. Auto-seed (`AUTO_SEED_DEMO=1`) restores only the fictional demo project, not user data. For durable data, provision a hosted PostgreSQL database and set `DATABASE_URL` on the backend Vercel project (see "Environment variables" below). Until then, treat the live demo as a showcase, not a system of record.

Other honest limitations (also in the README): no LLM key is set, so AI runs the clearly labelled rule-based fallback; RTM export is CSV + print-to-PDF (no native Excel/PDF); no Playwright suite; header-based demo roles, not real authentication.

## Environment variables to set in hosting dashboards

Set these in the **Vercel dashboard** for the relevant project. Never commit them to the repo.

| Variable | Where | Value |
|---|---|---|
| `VITE_API_URL` | `validai-platform` (frontend) | `https://validai-backend.vercel.app` — set for production + preview |
| `AUTO_SEED_DEMO` | `validai-backend` (backend) | `1` — auto-seed the fictional demo project on a fresh ephemeral DB |
| `DATABASE_URL` | `validai-backend` (backend) | PostgreSQL connection string from a managed database (not provisioned yet — see below) |
| `CORS_ORIGINS` | `validai-backend` (backend, optional) | Extra allowed origins, comma-separated (the Vercel frontend + localhost are already allowed in code) |
| `OPENAI_API_KEY` | `validai-backend` (backend, optional) | OpenAI API key. Omit it to run the clearly labelled rule-based fallback. |
| `LLM_API_KEY` | `validai-backend` (backend, optional) | Alternative/generic LLM key, if used instead of OpenAI. |
| `LLM_MODEL` | `validai-backend` (backend, optional) | e.g. `gpt-4o-mini` (default) |

## Manual steps still needed

- [ ] **Auto-deploy on git push:** install the Vercel GitHub integration (connect the `cbvarsha/validai-platform` repo to both Vercel projects) so pushes to `main` deploy automatically. Until then, redeploys are manual (Vercel dashboard "Redeploy" or `npx vercel --prod` from `frontend/` / `backend/`).
- [ ] **Hosted PostgreSQL for production:** provision a managed Postgres database and set `DATABASE_URL` on the `validai-backend` project so user-created data survives cold starts/redeploys. The app already supports it (`DATABASE_URL` overrides SQLite); no code change is needed, but re-verify the live demo after switching.
- [ ] **LLM key (optional):** set `OPENAI_API_KEY` (or `LLM_API_KEY`) on the backend project if real LLM-backed AI is wanted; otherwise the labelled rule-based fallback stays in use. Redeploy the backend after adding the key.
- [ ] **GitHub Actions CI:** `.github/workflows/ci.yml` exists locally but is not yet on GitHub (previous push attempts returned 403 — the GitHub App installation may not cover workflow files). Upload it manually via the GitHub web UI (repo → Actions → "set up a workflow yourself", or Add file → Upload) so CI runs on push/PR.
- [ ] **Screenshots:** capture screenshots from the deployed app and add them to the README (see TEST_REPORT.md for the smoke-check record).

## Redeploying manually

```bash
# Frontend
cd frontend
npx vercel --prod        # deploys the validai-platform project

# Backend
cd backend
npx vercel --prod        # deploys the validai-backend project
```

After changing environment variables in the Vercel dashboard, redeploy the affected project for them to take effect. Verify afterwards: `GET https://validai-backend.vercel.app/health` should return `{"status": "ok", "service": "validai-backend"}`, and the frontend at https://validai-platform.vercel.app should list the demo project.

## Local development (unchanged)

The original local setup still applies: backend on `http://localhost:8000` (`cd backend && uvicorn app.main:app --reload --port 8000`), frontend on `http://localhost:5173` (`cd frontend && npm run dev`), SQLite file `./validai.db` in `backend/`. The Vercel-specific behaviour (`/tmp` DB, auto-seed) only activates when `VERCEL=1` / `AUTO_SEED_DEMO=1` are set, so local dev and tests are unaffected. See the README for the full installation steps.
