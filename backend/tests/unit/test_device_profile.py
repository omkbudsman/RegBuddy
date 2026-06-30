"""Unit tests for V2 device profile schema."""

from app.schemas.v2 import DeviceProfile, DeviceProfileFields, FieldProvenance


def test_device_profile_roundtrip():
    fields = DeviceProfileFields(
        intended_use="Monitor cardiac rhythm",
        device_description="Cloud-connected SaMD app",
        software_function="Signal processing",
    )
    profile = DeviceProfile(
        fields=fields,
        provenance={"intended_use": FieldProvenance(source="asserted")},
        combined_text="Monitor cardiac rhythm\nCloud-connected SaMD app",
        extractor_version="1.0.0",
    )
    data = profile.model_dump(mode="json")
    restored = DeviceProfile.model_validate(data)
    assert restored.fields.intended_use == fields.intended_use
    assert restored.provenance["intended_use"].source == "asserted"
