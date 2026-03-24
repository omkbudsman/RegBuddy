"""Product classification endpoints."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.schemas.product_code import ProductClassificationOut
from app.services.k510_query import get_product_classification

router = APIRouter(tags=["product-code"])


@router.get("/product-code/{product_code}", response_model=ProductClassificationOut)
def get_product_code(product_code: str, db: Session = Depends(get_db)) -> ProductClassificationOut:
    row = get_product_classification(db, product_code)
    if row is None:
        raise HTTPException(status_code=404, detail="Product code not found")
    return ProductClassificationOut.model_validate(row)
