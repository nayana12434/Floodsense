import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import settings, validate_runtime_settings
from .api import health, routes, weather, reports, predictions, maintenance


logger = logging.getLogger(__name__)

app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    description="Waterlogging-aware routing for Koramangala, Bengaluru.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "X-Prediction-Key", "Authorization"],
)

app.include_router(health.router, prefix="/api")
app.include_router(routes.router, prefix="/api")
app.include_router(weather.router, prefix="/api")
app.include_router(reports.router, prefix="/api")
app.include_router(predictions.router, prefix="/api")
app.include_router(maintenance.router, prefix="/api")


@app.on_event("startup")
async def startup():
    validate_runtime_settings()
