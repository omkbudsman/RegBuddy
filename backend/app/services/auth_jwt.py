"""JWT helpers for tenant-scoped API access (HS256)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import jwt

from app.core.config import Settings


class AuthError(Exception):
    """Invalid or missing token."""


@dataclass(frozen=True)
class TenantPrincipal:
    """Caller identity resolved from JWT."""

    tenant_id: str
    subject: str | None = None


def decode_bearer_token(token: str, settings: Settings) -> TenantPrincipal:
    """Validate HS256 JWT; require claim ``tenant_id``."""
    if not settings.jwt_secret.strip():
        raise AuthError("JWT_SECRET is not configured")
    try:
        payload: dict[str, Any] = jwt.decode(
            token,
            settings.jwt_secret,
            algorithms=[settings.jwt_algorithm],
            options={"require": ["exp"]},
        )
    except jwt.PyJWTError as e:
        raise AuthError(str(e)) from e
    tid = payload.get("tenant_id")
    if not tid or not isinstance(tid, str):
        raise AuthError("token missing tenant_id claim")
    tid = tid.strip()
    if not tid:
        raise AuthError("empty tenant_id")
    sub = payload.get("sub")
    sub_s = sub.strip() if isinstance(sub, str) and sub.strip() else None
    return TenantPrincipal(tenant_id=tid, subject=sub_s)


def issue_access_token(
    *,
    tenant_id: str,
    subject: str | None,
    settings: Settings,
    expires_in_seconds: int = 86400 * 7,
) -> str:
    """Mint a dev / service token (same secret as validation)."""
    from datetime import datetime, timedelta, timezone

    if not settings.jwt_secret.strip():
        raise ValueError("JWT_SECRET is not configured")
    now = datetime.now(tz=timezone.utc)
    claims: dict[str, Any] = {
        "tenant_id": tenant_id.strip(),
        "iat": now,
        "exp": now + timedelta(seconds=expires_in_seconds),
    }
    if subject:
        claims["sub"] = subject
    return jwt.encode(claims, settings.jwt_secret, algorithm=settings.jwt_algorithm)
