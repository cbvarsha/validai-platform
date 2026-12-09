# ValidAI — Deployment Guide

> **Deployment is pending — Vercel is not connected yet.** There is no live deployment URL. This guide describes the intended deployment steps so the project can be deployed once Vercel (and a backend host) are connected. Do not treat any step below as already done.

## Overview

| Part | Target | Notes |
|---|---|---|
| Frontend | Vercel | React + Vite app in `frontend/` |
| Backend | Render / Railway / Fly.io (to be decided) | FastAPI app in `backend/`, served by Uvicorn |
| Database | PostgreSQL (hosted, e.g. the backend host's managed Postgres) | SQLite is local-dev only |

## Frontend — Vercel

### Option A: Vercel dashboard (recommended for first deploy)

1. Connect Vercel to the GitHub account (`cbvarsha`) and import the repository `cbvarsha/validai-platform`.
2. Set the **Root Directory** to `frontend`.
3. Framework preset: **Vite**. Vercel should auto-detect this from `frontend/`.
4. Build command: `npm run build`
5. Output directory: `dist`
6. Set the environment variable `VITE_API_URL` to the deployed backend URL (e.g. `https://<backend-host>/` — the real URL is only known once the backend is deployed). See "Environment variables" below.
7. Deploy. Vercel will build the frontend and give it a `*.vercel.app` URL.

### Option B: Vercel CLI

```bash
cd frontend
npx vercel          # first run: link the project, set root directory to frontend
npx vercel --prod   # production deploy
```

### Root `vercel.json`

A `vercel.json` is included at the repository root as a **starting point** for a monorepo-style Vercel project (framework `vite`, build command and output directory pointing at `frontend/`). If the Vercel dashboard is used, configure the project with root directory `frontend` as in Option A — the dashboard settings take precedence over `vercel.json`, and the root file is there so the repo also works for CLI-based deploys. Verify the final configuration in the Vercel dashboard after the first deploy; do not assume the checked-in file alone is sufficient.

## Backend — hosting options

The backend is a standard FastAPI application (`backend/app/main.py`, served with `uvicorn app.main:app --host 0.0.0.0 --port $PORT`). Any host that runs a Python web service works. Generic steps for the common options:

### Render

1. Create a new **Web Service** from the GitHub repo.
2. Root directory: `backend` (or leave root and set the start command accordingly).
3. Build command: `pip install -r requirements.txt`
4. Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
5. Add a managed **PostgreSQL** database and set `DATABASE_URL` from it.
6. Set the remaining environment variables (below) in the Render dashboard.
7. Deploy and note the service URL — that is the value for the frontend's `VITE_API_URL`.

### Railway

1. Create a new project from the GitHub repo.
2. Set the service root to `backend` (or use a `railway.json` / start command `uvicorn app.main:app --host 0.0.0.0 --port $PORT`).
3. Add a PostgreSQL plugin; Railway exposes it as `DATABASE_URL` automatically.
4. Set the remaining environment variables in the Railway dashboard.
5. Deploy and note the service URL for `VITE_API_URL`.

### Fly.io

1. `cd backend && fly launch` (follow the prompts; choose a Postgres database when offered).
2. Set secrets with `fly secrets set OPENAI_API_KEY=...` (only if an LLM key is used) — never put secrets in `fly.toml`.
3. `fly deploy` and note the app URL for `VITE_API_URL`.

No backend host has been chosen and no backend URL exists yet — the steps above are generic and contain no real deployment URLs.

## Environment variables to set in hosting dashboards

Set these in the **hosting dashboard** (Vercel for the frontend, the backend host for the backend). Never commit them to the repo.

| Variable | Where | Value |
|---|---|---|
| `VITE_API_URL` | Vercel (frontend) | Deployed backend URL, e.g. `https://<backend-host>` — set only after the backend is deployed |
| `DATABASE_URL` | Backend host | PostgreSQL connection string from the managed database |
| `OPENAI_API_KEY` | Backend host (optional) | OpenAI API key. Omit it to run the clearly labelled rule-based fallback. |
| `LLM_API_KEY` | Backend host (optional) | Alternative/generic LLM key, if used instead of OpenAI. |
| `LLM_MODEL` | Backend host (optional) | e.g. `gpt-4o-mini` (default) |

## Manual deploy checklist

Use this checklist when performing the first deployment:

- [ ] Backend tests pass locally (`cd backend && pytest -v`) and in CI.
- [ ] Frontend builds locally (`cd frontend && npm run build`).
- [ ] Backend host chosen; service created from `cbvarsha/validai-platform`, branch `main`.
- [ ] Managed PostgreSQL provisioned; `DATABASE_URL` set on the backend host.
- [ ] Backend environment variables set (`DATABASE_URL`; `OPENAI_API_KEY`/`LLM_API_KEY` only if an LLM is wanted; `LLM_MODEL` if non-default).
- [ ] Backend deployed; `GET <backend-url>/health` returns `{"status": "ok"}` (see [api.md](api.md)).
- [ ] Demo data seeded on the deployed backend (`POST <backend-url>/api/v1/seed/demo`).
- [ ] Vercel project created from the repo with root directory `frontend`.
- [ ] `VITE_API_URL` set in Vercel to the deployed backend URL.
- [ ] Frontend deployed; app loads and lists the seeded demo project.
- [ ] Smoke checks pass: create a requirement, run AI review (note whether LLM or fallback is labelled), generate a risk and a test case, approve as QA, check the RTM and audit trail.
- [ ] README "Live demo" section and this guide updated with the real URLs.
- [ ] Screenshots captured from the deployed app and added to the README (see TEST_REPORT.md for the smoke-check record).
