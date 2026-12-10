"""ValidAI backend — FastAPI application."""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .database import init_db
from .routers import approvals, dashboard, defects, knowledge, projects, requirements, risks, rtm, seed, tests


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="ValidAI",
    description="AI-powered Computerised System Validation (CSV) platform for pharma/biotech.",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173", "http://127.0.0.1:3000", "http://127.0.0.1:5173"],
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
