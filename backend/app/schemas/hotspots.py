# backend/app/schemas/hotspots.py

from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime
from app.schemas.geo import GeoJSONFeatureCollection

class HotspotDetectionSummary(BaseModel):
    detected_at: datetime
    cluster_count: int
    total_affected_population: int
    severity: str
    hotspots_layer: GeoJSONFeatureCollection

class HotspotDetectionRequest(BaseModel):
    aqi_threshold: float = 100.0
    eps_km: float = 5.0
    min_samples: int = 1