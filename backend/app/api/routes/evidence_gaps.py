"""L4 evidence-gap analysis (deterministic rules + citations)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.api.deps import client_ip, get_db, get_settings_dep, get_tenant_principal
from app.core.config import Settings
from app.schemas.evidence_gap import EvidenceGapsRequest, EvidenceGapsResponse
from app.services.audit_log import record_audit
from app.services.auth_jwt import TenantPrincipal
from app.services.evidence_gap import analyze_evidence_gaps

router = APIRouter(tags=["evidence-gaps"])


@router.post(
    "/device/evidence-gaps",
    response_model=EvidenceGapsResponse,
    summary="L4 deterministic evidence-gap suggestions",
)
def post_evidence_gaps(
    request: Request,
    body: EvidenceGapsRequest,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings_dep),
    principal: TenantPrincipal | None = Depends(get_tenant_principal),
) -> EvidenceGapsResponse:
    """
    Runs Layer 2 extraction, an **internal** L3 match pass for context, then the versioned L4 rule pack.
    Outputs are **recommendations** for human review, not regulatory determinations.
    """
    effective_tenant: str | None = None
    if body.intake_id:
        if settings.auth_mode == "jwt":
            if principal is None:
                raise HTTPException(
                    status_code=401,
                    detail="Authentication required when intake_id is set",
                )
            effective_tenant = principal.tenant_id
            if body.tenant_id and body.tenant_id.strip() != effective_tenant:
                raise HTTPException(status_code=403, detail="tenant_id does not match token")
        else:
            if not body.tenant_id or not body.tenant_id.strip():
                raise HTTPException(
                    status_code=400,
                    detail="tenant_id is required with intake_id when AUTH_MODE=disabled",
                )
            effective_tenant = body.tenant_id.strip()
    elif body.tenant_id:
        raise HTTPException(
            status_code=400,
            detail="tenant_id without intake_id is not allowed; omit both to use text fields only.",
        )

    try:
        resp = analyze_evidence_gaps(
            db,
            intended_use=body.intended_use,
            device_description=body.device_description,
            tenant_id=effective_tenant,
            intake_id=body.intake_id,
            match_top_k=body.match_top_k,
        )
    except ValueError as e:
        msg = str(e)
        if msg == "intake_not_found":
            raise HTTPException(status_code=404, detail="Intake not found for tenant") from None
        if msg == "no_text":
            raise HTTPException(
                status_code=400,
                detail="No text provided: set intended_use/device_description or a populated intake.",
            ) from None
        raise HTTPException(status_code=400, detail=msg) from None

    if body.intake_id and effective_tenant:
        record_audit(
            db,
            tenant_id=effective_tenant,
            action="evidence_gaps.with_intake",
            resource_type="intake",
            resource_id=body.intake_id.strip(),
            actor_sub=principal.subject if principal else None,
            path=str(request.url.path),
            client_ip=client_ip(request),
            detail={"gaps_count": len(resp.gaps), "rules_version": resp.rules_version},
        )
        db.commit()
    return resp
