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
