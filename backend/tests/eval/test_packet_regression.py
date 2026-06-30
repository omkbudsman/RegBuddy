"""Packet regression smoke test (structure only; no DB)."""

from app.schemas.v2 import DeviceProfile, DeviceProfileFields, PredicateGapPacket


def test_packet_schema_version():
    packet = PredicateGapPacket(
        project_id="test",
        workflow_run_id="run",
        device_profile=DeviceProfile(fields=DeviceProfileFields(intended_use="x")),
        version_manifest={"rules_version": "1.1.0"},
    )
    data = packet.model_dump(mode="json")
    assert data["packet_version"] == "2.0.0"
    assert data["version_manifest"]["rules_version"] == "1.1.0"
