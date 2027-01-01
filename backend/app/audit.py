"""Append-only audit logging helpers and schemas."""

import hashlib
import json
from datetime import datetime

from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import AuditLog


class AuditLogView(BaseModel):
    id: str
    organization_id: str
    actor_id: str
    action: str
    resource_type: str
    resource_id: str
    payload_hash: str
    details_json: dict
    ip_address: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


def compute_payload_hash(payload: dict) -> str:
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def record_audit_event(
    db: Session,
    *,
    organization_id: str,
    action: str,
    resource_type: str,
    resource_id: str,
    details: dict | None = None,
    actor_id: str = "local-user",
    ip_address: str | None = None,
    commit: bool = True,
) -> AuditLog:
    payload = details or {}
    entry = AuditLog(
        organization_id=organization_id,
        actor_id=actor_id,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        payload_hash=compute_payload_hash(payload),
        details_json=payload,
        ip_address=ip_address,
    )
    db.add(entry)
    if commit:
        db.commit()
        db.refresh(entry)
    return entry


def list_audit_events(
    db: Session,
    *,
    organization_id: str,
    resource_id: str | None = None,
    limit: int = 50,
) -> list[AuditLog]:
    stmt = (
        select(AuditLog)
        .where(AuditLog.organization_id == organization_id)
        .order_by(AuditLog.created_at.desc())
        .limit(limit)
    )
    if resource_id:
        stmt = stmt.where(AuditLog.resource_id == resource_id)
    return list(db.scalars(stmt))
