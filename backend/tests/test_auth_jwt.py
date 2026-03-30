"""JWT and tenant resolution (no DB)."""

import pytest
from fastapi import HTTPException

from app.api.deps import resolve_intake_tenant_id
from app.core.config import Settings
from app.services.auth_jwt import AuthError, TenantPrincipal, decode_bearer_token, issue_access_token


def test_jwt_roundtrip() -> None:
    s = Settings.model_construct(
        auth_mode="jwt",
        jwt_secret="test-secret-for-jwt-unit-tests",
    )
    tok = issue_access_token(tenant_id="tenant-a", subject="user-1", settings=s, expires_in_seconds=3600)
    p = decode_bearer_token(tok, s)
    assert p.tenant_id == "tenant-a"
    assert p.subject == "user-1"


def test_jwt_rejects_wrong_secret() -> None:
    s = Settings.model_construct(auth_mode="jwt", jwt_secret="a")
    tok = issue_access_token(tenant_id="t", subject=None, settings=s)
    bad = Settings.model_construct(auth_mode="jwt", jwt_secret="b")
    with pytest.raises(AuthError):
        decode_bearer_token(tok, bad)


def test_resolve_intake_tenant_disabled() -> None:
    s = Settings.model_construct(auth_mode="disabled")
    assert resolve_intake_tenant_id(s, None, "  acme  ") == "acme"


def test_resolve_intake_tenant_jwt() -> None:
    s = Settings.model_construct(auth_mode="jwt")
    p = TenantPrincipal(tenant_id="org-1", subject="sub")
    assert resolve_intake_tenant_id(s, p, None) == "org-1"
    assert resolve_intake_tenant_id(s, p, "org-1") == "org-1"


def test_resolve_disabled_requires_tenant() -> None:
    s = Settings.model_construct(auth_mode="disabled")
    with pytest.raises(HTTPException) as ei:
        resolve_intake_tenant_id(s, None, None)
    assert ei.value.status_code == 400


def test_resolve_jwt_tenant_mismatch() -> None:
    s = Settings.model_construct(auth_mode="jwt")
    p = TenantPrincipal(tenant_id="a")
    with pytest.raises(HTTPException) as ei:
        resolve_intake_tenant_id(s, p, "b")
    assert ei.value.status_code == 403
