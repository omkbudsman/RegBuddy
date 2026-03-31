"""FastAPI application: RegBuddy Layer 2 (510(k), classifications, guidance, retrieval)."""

from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.api.router import api_router
from app.core.config import get_settings
from app.core.logging import setup_logging

setup_logging()
settings = get_settings()

app = FastAPI(
    title="RegBuddy Layer 2",
    version="0.1.0",
    description="FDA 510(k) regulatory data API (Layer 2): metadata, ETL, and retrieval endpoints.",
)
origins = [o.strip() for o in settings.cors_allow_origins.split(",") if o.strip()]
if settings.deployment_env in {"pilot", "prod"} and (not origins or origins == ["*"]):
    # Fail-safe in non-dev: require explicit allowlist.
    origins = ["http://localhost"]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(api_router)

_pilot = Path(__file__).resolve().parent / "static" / "pilot"
if _pilot.is_dir():
    app.mount("/pilot", StaticFiles(directory=str(_pilot), html=True), name="pilot")
