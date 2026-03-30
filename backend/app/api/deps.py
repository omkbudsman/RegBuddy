"""FastAPI dependencies."""

from __future__ import annotations

from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.config import Settings, get_settings
from app.db.session import get_db
from app.services.auth_jwt import AuthError, TenantPrincipal, decode_bearer_token

__all__ = [
    "get_db",
    "get_settings_dep",
    "get_tenant_principal",
    "resolve_intake_tenant_id",
    "client_ip",
]

_bearer_scheme = HTTPBearer(auto_error=False)


def get_settings_dep() -> Settings:
    return get_settings()


async def get_tenant_principal(
    creds: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
    settings: Settings = Depends(get_settings_dep),
) -> TenantPrincipal | None:
    if settings.auth_mode == "disabled":
        return None
    if creds is None or not creds.credentials:
        raise HTTPException(status_code=401, detail="Missing bearer token")
    try:
        return decode_bearer_token(creds.credentials, settings)
    except AuthError as e:
        raise HTTPException(status_code=401, detail=str(e)) from None


def resolve_intake_tenant_id(
    settings: Settings,
    principal: TenantPrincipal | None,
    client_tenant_id: str | None,
) -> str:
    """Resolve tenant for intake routes: JWT claim wins when ``AUTH_MODE=jwt``."""
    if settings.auth_mode == "disabled":
        if not client_tenant_id or not str(client_tenant_id).strip():
            raise HTTPException(
                status_code=400,
                detail="tenant_id is required when AUTH_MODE=disabled",
            )
        return str(client_tenant_id).strip()
    assert principal is not None  # jwt mode always has principal from Depends
    ct = str(client_tenant_id).strip() if client_tenant_id else None
    if ct and ct != principal.tenant_id:
        raise HTTPException(status_code=403, detail="tenant_id does not match token")
    return principal.tenant_id


def client_ip(request: Request) -> str | None:
    xff = request.headers.get("x-forwarded-for")
    if xff:
        return xff.split(",")[0].strip()[:64]
    if request.client:
        return request.client.host
    return None
