"""API v1 router aggregation."""

from fastapi import APIRouter

from app.api.v1.endpoints import (
    villages,
    scenarios,
    dashboard,
    approval,
    data_quality,
    seed,
    speech
)

api_router = APIRouter()

# Include endpoint routers
api_router.include_router(
    villages.router,
    prefix="/villages",
    tags=["Villages"]
)

api_router.include_router(
    scenarios.router,
    prefix="/scenarios",
    tags=["Scenarios"]
)

api_router.include_router(
    dashboard.router,
    prefix="/dashboard",
    tags=["Dashboard"]
)

api_router.include_router(
    approval.router,
    prefix="/approval",
    tags=["Approval"]
)

api_router.include_router(
    data_quality.router,
    prefix="/data-quality",
    tags=["Data Quality"]
)

api_router.include_router(
    seed.router,
    prefix="/admin",
    tags=["Admin"]
)

api_router.include_router(
    speech.router,
    prefix="/speech",
    tags=["Speech"]
)
