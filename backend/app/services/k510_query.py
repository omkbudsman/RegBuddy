"""510(k) and product classification queries."""

from sqlalchemy.orm import Session, joinedload

from app.models.k510_record import K510Record
from app.models.product_classification import ProductClassification


def get_k510_by_number(db: Session, k_number: str) -> K510Record | None:
    """Load a 510(k) row with optional summary sections."""
    return (
        db.query(K510Record)
        .options(
            joinedload(K510Record.summary_sections),
        )
        .filter(K510Record.k_number == k_number.strip().upper())
        .first()
    )


def get_product_classification(db: Session, product_code: str) -> ProductClassification | None:
    """Load classification by product code (case-insensitive)."""
    return (
        db.query(ProductClassification)
        .filter(ProductClassification.product_code == product_code.strip().upper())
        .first()
    )
