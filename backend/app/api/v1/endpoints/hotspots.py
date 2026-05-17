# backend/app/api/v1/endpoints/hotspots.py
"""
Hotspot detection endpoints.

GET  /api/v1/hotspots/latest
  Returns the most recent hotspot polygons. If none exist (e.g., first
  request after startup), automatically triggers detection with default
  parameters so the map always has data to display.

POST /api/v1/hotspots/detect
  Manually trigger detection with custom parameters.
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from datetime import datetime, timedelta

from app.core.database import get_db
from app.services import hotspot_service
from app.schemas.hotspots import HotspotDetectionRequest
from app.schemas.geo import GeoJSONFeatureCollection
from app.models.domain import SpatialHotspot

router = APIRouter()


@router.get("/latest", response_model=GeoJSONFeatureCollection)
def get_latest_hotspots(db: Session = Depends(get_db)):
    """
    Returns recent hotspot GeoJSON.
    Auto-detects if no hotspots exist in the last 6 hours.
    """
    # Check for recent hotspots
    cutoff = datetime.utcnow() - timedelta(hours=6)
    recent_count = (
        db.query(SpatialHotspot)
        .filter(SpatialHotspot.detected_at >= cutoff)
        .count()
    )

    if recent_count == 0:
        # Auto-trigger with defaults tuned for Bengaluru's 5-sensor setup
        try:
            hotspot_service.detect_pollution_hotspots(
                db, threshold=80.0, eps_km=15.0, min_samples=1
            )
        except Exception as e:
            # Non-fatal: return empty if detection fails
            pass

    return hotspot_service.get_hotspots_geojson(db)


@router.post("/detect", response_model=GeoJSONFeatureCollection)
def trigger_hotspot_detection(
    req: HotspotDetectionRequest,
    db: Session = Depends(get_db),
):
    """
    Manually trigger hotspot detection with custom parameters,
    then return the resulting GeoJSON.
    """
    try:
        hotspot_service.detect_pollution_hotspots(
            db,
            threshold=req.aqi_threshold,
            eps_km=req.eps_km,
            min_samples=req.min_samples,
        )
        return hotspot_service.get_hotspots_geojson(db)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
