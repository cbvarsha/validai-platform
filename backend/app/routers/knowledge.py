"""RAG knowledge-base endpoints."""
from fastapi import APIRouter, Query

from ..schemas import KnowledgeEntryOut
from ..services.rag import load_knowledge_base, retrieve

router = APIRouter(tags=["knowledge"])


@router.get("/api/v1/knowledge", response_model=list[KnowledgeEntryOut])
def list_knowledge(source: str | None = Query(default=None), q: str | None = Query(default=None)):
    entries = load_knowledge_base()
    if source:
        entries = [e for e in entries if e["source"].lower() == source.lower()]
    if q:
        entries = retrieve(q, top_n=len(entries))
        if source:
            entries = [e for e in entries if e["source"].lower() == source.lower()]
    return entries
