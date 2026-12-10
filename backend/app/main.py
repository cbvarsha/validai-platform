"""ValidAI backend — FastAPI application."""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

import os

from .database import init_db
from .routers import approvals, dashboard, defects, knowledge, projects, requirements, risks, rtm, seed, tests

# CORS origins: localhost for dev, the Vercel frontend for the live demo,
# plus any extra origin supplied via CORS_ORIGINS (comma-separated).
_CORS_ORIGINS = [
    "http://localhost:3000",
    "http://localhost:5173",
    "http://127.0.0.1:3000",
    "http://127.0.0.1:5173",
    "https://validai-platform.vercel.app",
]
_EXTRA = os.environ.get("CORS_ORIGINS", "")
if _EXTRA:
    _CORS_ORIGINS += [o.strip() for o in _EXTRA.split(",") if o.strip()]


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    # Demo auto-seed (Vercel only): the serverless SQLite DB in /tmp is
    # ephemeral per function instance, so a fresh instance would otherwise
    # show an empty project list. When AUTO_SEED_DEMO=1 (set on the Vercel
    # backend project), seed the fictional demo project if the DB has no
    # projects yet. seed_demo() is idempotent. Local dev and tests do not
    # set this, so their behaviour is unchanged.
    if os.environ.get("AUTO_SEED_DEMO") == "1":
        from .database import SessionLocal
        from .models import Project
        from .seed_data import seed_demo

        db = SessionLocal()
        try:
            if db.query(Project).count() == 0:
                seed_demo(db)
        finally:
            db.close()
    yield


app = FastAPI(
    title="ValidAI",
    description="AI-powered Computerised System Validation (CSV) platform for pharma/biotech.",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=_CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health():
    return {"status": "ok", "service": "validai-backend"}


app.include_router(projects.router)
app.include_router(requirements.router)
app.include_router(risks.router)
app.include_router(tests.router)
app.include_router(rtm.router)
app.include_router(defects.router)
app.include_router(approvals.router)
app.include_router(dashboard.router)
app.include_router(knowledge.router)
app.include_router(seed.router)
