"""L4 evidence-gap analysis (deterministic rules + citations)."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.schemas.evidence_gap import EvidenceGapsRequest, EvidenceGapsResponse
from app.services.evidence_gap import analyze_evidence_gaps

router = APIRouter(tags=["evidence-gaps"])


@router.post(
    "/device/evidence-gaps",
    response_model=EvidenceGapsResponse,
    summary="L4 deterministic evidence-gap suggestions",
)
def post_evidence_gaps(
    body: EvidenceGapsRequest,
    db: Session = Depends(get_db),
) -> EvidenceGapsResponse:
    """
    Runs Layer 2 extraction, an **internal** L3 match pass for context, then the versioned L4 rule pack.
    Outputs are **recommendations** for human review, not regulatory determinations.
    """
    if (body.intake_id is None) ^ (body.tenant_id is None):
        raise HTTPException(
            status_code=400,
            detail="Provide both tenant_id and intake_id, or neither (use text fields only).",
        )
    try:
        return analyze_evidence_gaps(
            db,
            intended_use=body.intended_use,
            device_description=body.device_description,
            tenant_id=body.tenant_id,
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
