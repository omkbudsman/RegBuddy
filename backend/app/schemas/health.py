"""Response model for ``GET /health``."""

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    """Service liveness and coarse database connectivity."""

    status: str = Field(default="ok", description="Overall health label")
    database: str = Field(default="unknown", description="Database probe result")
