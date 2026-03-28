"""510(k) record endpoints."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.schemas.k510 import K510RecordOut, K510SummarySectionOut
from app.services.k510_query import get_k510_by_number

router = APIRouter(tags=["k510"])


@router.get("/k510/{k_number}", response_model=K510RecordOut)
def get_k510(k_number: str, db: Session = Depends(get_db)) -> K510RecordOut:
    row = get_k510_by_number(db, k_number.strip().upper())
    if row is None:
        raise HTTPException(status_code=404, detail="510(k) record not found")
    sections = row.summary_sections
    return K510RecordOut(
        k_number=row.k_number,
        device_name=row.device_name,
        applicant=row.applicant,
        product_code=row.product_code,
        advisory_committee=row.advisory_committee,
        date_received=row.date_received,
        decision_date=row.decision_date,
        decision=row.decision,
        summary_url=row.summary_url,
        statement_url=row.statement_url,
        source_document_id=row.source_document_id,
        summary_sections=K510SummarySectionOut.model_validate(sections)
        if sections
        else None,
    )
