"""Persist append-only audit rows for intake-related API actions."""

from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from app.models.audit_event import AuditEvent


def record_audit(
    db: Session,
    *,
    tenant_id: str,
    action: str,
    resource_type: str,
    resource_id: str,
    actor_sub: str | None = None,
    path: str | None = None,
    client_ip: str | None = None,
    detail: dict[str, Any] | None = None,
) -> None:
    db.add(
        AuditEvent(
            tenant_id=tenant_id[:256],
            actor_sub=actor_sub[:256] if actor_sub else None,
            action=action[:64],
            resource_type=resource_type[:64],
            resource_id=resource_id[:512],
            path=path[:512] if path else None,
            client_ip=client_ip[:64] if client_ip else None,
            detail_json=detail,
        )
    )
