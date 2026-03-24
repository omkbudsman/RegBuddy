"""Health endpoint: optional integration test when Postgres is available."""

import os

import pytest
from fastapi.testclient import TestClient

from app.main import app

pytestmark = pytest.mark.skipif(
    not os.environ.get("RUN_INTEGRATION_TESTS"),
    reason="Set RUN_INTEGRATION_TESTS=1 and run Postgres with migrations applied.",
)


def test_health_returns_json() -> None:
    client = TestClient(app)
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert "status" in data and "database" in data
    assert data["status"] in ("ok", "degraded")
