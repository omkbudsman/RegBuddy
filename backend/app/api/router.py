"""Aggregate API routes."""

from fastapi import APIRouter

from app.api.routes import device_match, features, health, k510, product_code

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(k510.router)
api_router.include_router(product_code.router)
api_router.include_router(device_match.router)
api_router.include_router(features.router)
