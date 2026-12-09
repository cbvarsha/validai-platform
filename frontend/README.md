# ValidAI — Frontend

AI-powered Computerised System Validation (CSV) platform for pharma / biotech / medical devices.
React 18 + Vite + TypeScript + Tailwind CSS. No paid services, no API keys.

## Run

```bash
cd frontend
npm install
npm run dev        # http://localhost:5173
npm run build      # production build (tsc + vite build)
npm run preview    # serve the production build locally
```

## Backend

The frontend talks to the ValidAI backend (FastAPI) at the URL in `VITE_API_URL`
(default `http://localhost:8000`). Copy `.env.example` to `.env` to override:

```bash
cp .env.example .env   # VITE_API_URL=http://localhost:8000
```

In dev, `/api` requests are proxied to `VITE_API_URL` (see `vite.config.ts`).
If the backend is not running, pages show a clear error state and the header
shows "API: Unreachable" — the app still builds and loads.

## Roles

Use the role switcher in the header (Author / QA Reviewer / Administrator) plus
your name. Every request sends `X-User-Role` and `X-User-Name` headers.
Only QA Reviewer / Administrator can approve risks, approvals and project status.
A 403 from the backend is shown as a visible message, never a crash.

## Pages

| Route | Page |
| --- | --- |
| `/` | Dashboard — progress, coverage %, risk distribution, test results, readiness + gaps, "Load demo project" |
| `/projects` | Project list + create form |
| `/requirements` | Requirements with AI Review (findings + citations, rule-based-fallback badge), approve/edit |
| `/risks` | Risk table with S/P/D and colour-coded RPS bands, AI generation, QA/Admin approve/reject |
| `/tests` | Test scripts grouped/filtered by type, AI generation, execute form (Pass/Fail, evidence, comments) |
| `/rtm` | Traceability matrix (Requirement → Risks → Tests → Results → Defects), CSV export, Print / Save as PDF |
| `/qa` | Approvals, project status workflow (Draft → In Review → Approved/Rejected), hash-chained audit trail |
| `/knowledge` | Searchable regulatory references (GAMP 5, EU GMP Annex 11, FDA 21 CFR Part 11, ALCOA+) |

Key rules enforced in the UI: AI never approves — release requires human approval.
AI reviews labelled "Rule-based fallback — not an LLM" when the backend model is
`rule-based-fallback-v1`. Knowledge-base references are guidance, not certification.

## Structure

```
src/
  lib/api.ts        Typed fetch client + all API types
  lib/role.tsx      Role + selected-project context (persisted in localStorage)
  lib/hooks.ts      useAsync loading/error/403 helper
  components/       Layout (sidebar + header), Badge, StatCard, ui (Modal, Field, Loading, ErrorBox, EmptyState)
  pages/            One component per route
  App.tsx           React Router setup
```

## Demo data

From the Dashboard, click **Load demo project** (POST `/api/v1/seed/demo`) to create
the fictional "Batch Quality Analytics Dashboard — Demo" project. All demo data is
fictional; no client data is used.
