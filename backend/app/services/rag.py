"""RAG retrieval over the local GxP knowledge base.

Retrieval is keyword-overlap scoring against the curated knowledge_base.json
entries. Only these entries are ever cited — clause numbers are never
fabricated. No external service is used.
"""
import json
import re
from pathlib import Path

_KB_PATH = Path(__file__).resolve().parent.parent / "data" / "knowledge_base.json"

_STOPWORDS = {
    "the", "a", "an", "and", "or", "of", "to", "in", "on", "for", "with", "by",
    "is", "are", "be", "should", "must", "shall", "it", "its", "as", "at",
    "from", "that", "this", "user", "system", "data", "ensure", "able",
}

_cache: list[dict] | None = None


def load_knowledge_base() -> list[dict]:
    global _cache
    if _cache is None:
        with open(_KB_PATH, encoding="utf-8") as f:
            _cache = json.load(f)
    return list(_cache)


def _tokens(text: str) -> set[str]:
    words = re.findall(r"[a-z0-9]+", (text or "").lower())
    return {w for w in words if w not in _STOPWORDS and len(w) > 2}


def retrieve(query: str, top_n: int = 3) -> list[dict]:
    """Return the top_n knowledge-base entries by keyword-overlap score."""
    query_tokens = _tokens(query)
    scored: list[tuple[int, dict]] = []
    for entry in load_knowledge_base():
        haystack = " ".join([entry.get("topic", ""), entry.get("summary", ""), entry.get("guidance", "")])
        overlap = len(query_tokens & _tokens(haystack))
        # Small boost when the source name itself appears in the query.
        if entry["source"].lower().split()[0] in query.lower():
            overlap += 1
        scored.append((overlap, entry))
    scored.sort(key=lambda s: (-s[0], s[1]["id"]))
    return [e for score, e in scored[:top_n] if score > 0] or [e for _, e in scored[:top_n]]


def format_citations(entries: list[dict]) -> list[dict]:
    return [
        {"id": e["id"], "source": e["source"], "topic": e["topic"], "summary": e["summary"]}
        for e in entries
    ]
