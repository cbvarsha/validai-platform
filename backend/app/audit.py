"""Append-only audit log with a SHA-256 hash chain.

hash = sha256(prev_hash + timestamp + actor + action + entity_id + details)
The timestamp is stored as ISO-8601 (UTC) and the same string is hashed.
prev_hash is the previous entry's hash for the same project, or "GENESIS".
"""
import hashlib
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from .models import AuditLog

GENESIS = "GENESIS"


def compute_hash(prev_hash: str, timestamp: str, actor: str, action: str, entity_id: str, details: str) -> str:
    payload = prev_hash + timestamp + actor + action + entity_id + details
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def append_audit(
    db: Session,
    *,
    project_id: int | None,
    actor: str,
    role: str,
    action: str,
    entity_type: str,
    entity_id: str,
    details: str = "",
) -> AuditLog:
    last = (
        db.query(AuditLog)
        .filter(AuditLog.project_id == project_id)
        .order_by(AuditLog.id.desc())
        .first()
    )
    prev_hash = last.hash if last else GENESIS
    ts = datetime.now(timezone.utc)
    ts_str = ts.isoformat()
    entry = AuditLog(
        project_id=project_id,
        actor=actor,
        role=role,
        action=action,
        entity_type=entity_type,
        entity_id=str(entity_id),
        details=details or "",
        timestamp=ts,
        prev_hash=prev_hash,
        hash=compute_hash(prev_hash, ts_str, actor, action, str(entity_id), details or ""),
    )
    db.add(entry)
    db.flush()
    return entry


def verify_chain(entries: list[AuditLog]) -> bool:
    """Recompute every hash in order; True only if the whole chain is intact."""
    prev = GENESIS
    for e in entries:
        ts_str = e.timestamp.isoformat() if isinstance(e.timestamp, datetime) else str(e.timestamp)
        # SQLite may return naive datetimes; the stored hash used the UTC-aware
        # isoformat. Normalise: if naive, treat as UTC (same wall-clock string
        # minus offset is not identical, so recompute with the stored value's
        # original form when possible). We stored ts.isoformat() with +00:00.
        if isinstance(e.timestamp, datetime) and e.timestamp.tzinfo is None:
            ts_str = e.timestamp.isoformat() + "+00:00"
        expected = compute_hash(prev, ts_str, e.actor, e.action, str(e.entity_id), e.details or "")
        if expected != e.hash or e.prev_hash != prev:
            return False
        prev = e.hash
    return True
