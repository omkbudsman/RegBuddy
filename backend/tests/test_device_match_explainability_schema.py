"""Integration: L3 explainability fields are deterministic and structured."""

import os
import uuid
from datetime import date

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.models.k510_record import K510Record
from app.models.product_classification import ProductClassification
from app.services.device_match import match_device
from app.schemas.device_match import DeviceMatchRequest

pytestmark = pytest.mark.skipif(
    not os.environ.get("RUN_INTEGRATION_TESTS"),
    reason="Set RUN_INTEGRATION_TESTS=1 (requires Postgres + migrations).",
)


def test_l3_explainability_fields_present_and_stable() -> None:
    url = os.environ.get(
        "DATABASE_URL",
        "postgresql://regbuddy:regbuddy@127.0.0.1:5432/regbuddy",
    )
    engine = create_engine(url)
    suffix = uuid.uuid4().hex[:8].upper()
    k = f"K{suffix}"
    with Session(engine) as db:
        pc = ProductClassification(
            product_code=f"P{suffix[:2]}",
            device_name="Cloud software monitor",
            generic_name="remote monitoring software",
            regulation_number=None,
            medical_specialty=None,
            review_panel=None,
            device_class=None,
            review_office=None,
            is_exempt=None,
            exemption_limitations_text=None,
            raw_json={"seed": "test"},
            source_document_id=None,
        )
        db.merge(pc)
        db.merge(
            K510Record(
                k_number=k,
                device_name="Cloud software monitor",
                applicant="Acme",
                product_code=pc.product_code,
                advisory_committee=None,
                date_received=date(2024, 1, 1),
                decision_date=None,
                decision=None,
                summary_url=None,
                statement_url=None,
                raw_json={"seed": "test"},
                source_document_id=None,
            )
        )
        db.commit()

        req = DeviceMatchRequest(
            intended_use="Remote software monitoring device",
            device_description="Cloud-connected software with wireless features",
            top_k=5,
            include_query_features=True,
        )
        a = match_device(db, req)
        b = match_device(db, req)

        assert a.meta.query_feature_fingerprint == b.meta.query_feature_fingerprint
        assert a.product_code_candidates
        pc0 = a.product_code_candidates[0]
        assert pc0.candidate_basis is not None
        assert isinstance(pc0.matched_terms, list)
        assert isinstance(pc0.penalty_reasons, list)

        if a.similar_k510_records:
            k0 = a.similar_k510_records[0]
            assert k0.candidate_basis is not None
            assert isinstance(k0.matched_terms, list)
            assert isinstance(k0.penalty_reasons, list)
