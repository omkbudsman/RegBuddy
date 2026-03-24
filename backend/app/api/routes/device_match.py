"""Heuristic device matching."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.schemas.device_match import DeviceMatchRequest, DeviceMatchResponse
from app.services.device_match import match_device

router = APIRouter(tags=["device-match"])


@router.post("/device-match", response_model=DeviceMatchResponse)
def device_match(
    body: DeviceMatchRequest,
    db: Session = Depends(get_db),
) -> DeviceMatchResponse:
    return match_device(db, body)
