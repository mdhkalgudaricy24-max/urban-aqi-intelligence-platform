# backend/app/api/v1/router.py
from fastapi import APIRouter
from app.api.v1.endpoints import geo, hotspots, forecasts, exposure, advisory, stats

api_router = APIRouter()

api_router.include_router(geo.router,       prefix="/geo",       tags=["Geospatial"])
api_router.include_router(hotspots.router,  prefix="/hotspots",  tags=["Hotspot Detection"])
api_router.include_router(forecasts.router, prefix="/forecasts", tags=["AQI Forecasting"])
api_router.include_router(exposure.router,  prefix="/exposure",  tags=["Population Exposure"])
api_router.include_router(advisory.router,  prefix="/advisory",  tags=["AI Advisory Chatbot"])
api_router.include_router(stats.router,     prefix="/stats",     tags=["Live Statistics"])
