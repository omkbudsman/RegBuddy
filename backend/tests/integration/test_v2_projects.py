"""Integration tests for /v2/projects (requires RUN_INTEGRATION_TESTS=1 and Postgres)."""

from __future__ import annotations

import os

import pytest
from fastapi.testclient import TestClient

from app.main import app

pytestmark = pytest.mark.skipif(
    os.environ.get("RUN_INTEGRATION_TESTS") != "1",
    reason="Set RUN_INTEGRATION_TESTS=1 with Postgres",
)


@pytest.fixture
def client():
    return TestClient(app)


def test_v2_project_lifecycle(client: TestClient):
    r = client.post("/v2/projects", json={"name": "Test SaMD", "tenant_id": "test-tenant"})
    assert r.status_code == 200
    project = r.json()
    pid = project["id"]

    r2 = client.post(
        f"/v2/projects/{pid}/intake",
        json={
            "tenant_id": "test-tenant",
            "paste_text": "Cloud-connected cardiac monitoring SaMD for adults.",
            "fields": {
                "intended_use": "Monitor cardiac rhythm",
                "device_description": "Mobile app with cloud backend",
            },
        },
    )
    assert r2.status_code == 200

    r3 = client.post(f"/v2/projects/{pid}/run?tenant_id=test-tenant")
    assert r3.status_code == 200
    packet = r3.json()
    assert packet["project_id"] == pid
    assert "memo_sections" in packet

    r4 = client.get(f"/v2/projects/{pid}/graph?tenant_id=test-tenant")
    assert r4.status_code == 200
    assert r4.json()["entities"]
