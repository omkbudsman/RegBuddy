"""API tests for regulatory feature endpoints."""

import os

import pytest
from fastapi.testclient import TestClient

from app.main import app

pytestmark = pytest.mark.skipif(
    not os.environ.get("RUN_INTEGRATION_TESTS"),
    reason="Requires Postgres + migrations for product-code ranking in extraction.",
)


def test_post_device_features() -> None:
    client = TestClient(app)
    response = client.post(
        "/device/features",
        json={
            "intended_use": "Software for cardiac monitoring",
            "device_description": "Complies with IEC 62304 and uses machine learning.",
            "persist": False,
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert "features" in data
    assert data["features"]["ai_ml"]["present"] is True
    stds = data["features"].get("standards", [])
    assert any(s.get("canonical") == "IEC 62304" for s in stds)
