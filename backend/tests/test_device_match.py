"""Device match heuristic tests (integration with Postgres + pg_trgm)."""

import os

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

from app.schemas.device_match import DeviceMatchRequest
from app.services.device_match import match_device

pytestmark = pytest.mark.skipif(
    not os.environ.get("RUN_INTEGRATION_TESTS"),
    reason="Set RUN_INTEGRATION_TESTS=1 to run (requires Postgres + migrations + pg_trgm).",
)


def test_device_match_smoke() -> None:
    url = os.environ.get(
        "DATABASE_URL",
        "postgresql://regbuddy:regbuddy@127.0.0.1:5432/regbuddy",
    )
    engine = create_engine(url)
    with Session(engine) as db:
        db.execute(text("SELECT 1"))
        body = DeviceMatchRequest(
            intended_use="software device for monitoring",
            device_description="mobile medical application",
        )
        out = match_device(db, body)
        assert hasattr(out, "product_code_candidates")
        assert hasattr(out, "similar_k510_records")
        assert hasattr(out, "relevant_guidance")
        assert out.meta.extractor_version
        assert out.meta.feature_schema_version
        assert out.meta.query_feature_fingerprint
        assert out.query_features is None
        for lst in (out.product_code_candidates, out.similar_k510_records, out.relevant_guidance):
            for row in lst:
                assert row.score_components is not None
                assert row.score_components.final == row.score
                assert row.rationale


def test_device_match_top_k_and_query_features() -> None:
    url = os.environ.get(
        "DATABASE_URL",
        "postgresql://regbuddy:regbuddy@127.0.0.1:5432/regbuddy",
    )
    engine = create_engine(url)
    with Session(engine) as db:
        body = DeviceMatchRequest(
            intended_use="software for diagnosis",
            device_description="clinical decision support",
            top_k=3,
            include_query_features=True,
        )
        out = match_device(db, body)
        assert len(out.product_code_candidates) <= 3
        assert len(out.similar_k510_records) <= 3
        assert len(out.relevant_guidance) <= 3
        assert out.query_features is not None
        assert isinstance(out.query_features.boolean_signals, list)
