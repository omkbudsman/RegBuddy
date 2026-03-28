"""Product classification schema."""

from pydantic import BaseModel, ConfigDict


class ProductClassificationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    product_code: str
    device_name: str | None = None
    generic_name: str | None = None
    regulation_number: str | None = None
    medical_specialty: str | None = None
    review_panel: str | None = None
    device_class: str | None = None
    review_office: str | None = None
    is_exempt: bool | None = None
    exemption_limitations_text: str | None = None
    source_document_id: int | None = None
