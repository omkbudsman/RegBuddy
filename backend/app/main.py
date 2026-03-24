"""FastAPI application: RegBuddy Layer 1 (510(k), classifications, guidance, retrieval)."""

from fastapi import FastAPI

from app.api.router import api_router
from app.core.config import get_settings
from app.core.logging import setup_logging

setup_logging()
get_settings()

app = FastAPI(
    title="RegBuddy Layer 1",
    version="0.1.0",
    description="FDA 510(k) regulatory data API: metadata, ETL, and retrieval endpoints.",
)
app.include_router(api_router)
