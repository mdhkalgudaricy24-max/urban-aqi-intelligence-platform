# backend/app/api/v1/endpoints/stats.py
"""
Live aggregated statistics endpoint.
Powers the four KPI cards and the header connection status.

GET /api/v1/stats/live
"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func
from pydantic import BaseModel
from typing import Optional
from datetime import datetime, timedelta

from app.core.database import get_db
from app.models.domain import EnvSensor, AqiReading

router = APIRouter()


# ── Response schema ───────────────────────────────────────────────────────────

class LiveStatsResponse(BaseModel):
    sensor_count:           int
    active_sensor_count:    int
    average_aqi:            Optional[float]
    max_aqi:                Optional[float]
    min_aqi:                Optional[float]
    max_aqi_sensor_name:    Optional[str]
    aqi_category:           str
    high_risk_population:   int
    total_population:       int
    last_updated:           datetime
    data_freshness_minutes: Optional[int]


# ── Helpers ───────────────────────────────────────────────────────────────────

def _aqi_category(aqi: Optional[float]) -> str:
    if aqi is None:  return "Unknown"
    if aqi <= 50:    return "Good"
    if aqi <= 100:   return "Satisfactory"
    if aqi <= 200:   return "Moderate"
    if aqi <= 300:   return "Poor"
    if aqi <= 400:   return "Very Poor"
    return "Severe"


# ── Endpoint ──────────────────────────────────────────────────────────────────

@router.get("/live", response_model=LiveStatsResponse)
def get_live_stats(db: Session = Depends(get_db)):
    """
    Returns aggregated KPI data for the dashboard stats panel.
    Uses the most recent AQI reading per sensor from the last 24 hours.
    """
    total_sensors = db.query(func.count(EnvSensor.id)).scalar() or 0
    cutoff        = datetime.utcnow() - timedelta(hours=24)

    # Build latest-reading-per-sensor via correlated subquery approach
    sensors  = db.query(EnvSensor).all()
    readings = []
    oldest_ts = None

    for sensor in sensors:
        latest = (
            db.query(AqiReading)
            .filter(
                AqiReading.sensor_id == sensor.id,
                AqiReading.timestamp  >= cutoff,
            )
            .order_by(AqiReading.timestamp.desc())
            .first()
        )
        if latest and latest.overall_aqi is not None:
            readings.append({
                "sensor_name": sensor.name,
                "aqi":         latest.overall_aqi,
                "timestamp":   latest.timestamp,
            })
            if oldest_ts is None or latest.timestamp < oldest_ts:
                oldest_ts = latest.timestamp

    aqi_vals = [r["aqi"] for r in readings]
    avg_aqi  = round(sum(aqi_vals) / len(aqi_vals), 1) if aqi_vals else None
    max_aqi  = round(max(aqi_vals), 1)                  if aqi_vals else None
    min_aqi  = round(min(aqi_vals), 1)                  if aqi_vals else None

    max_sensor = next(
        (r["sensor_name"] for r in readings if r["aqi"] == max_aqi), "Unknown"
    ) if max_aqi else "Unknown"

    freshness = None
    if oldest_ts:
        freshness = int((datetime.utcnow() - oldest_ts).total_seconds() / 60)

    # Population exposure from ward data (rough estimate based on AQI threshold)
    # Full breakdown is available from /exposure/summary
    high_risk_pop = 0
    total_pop     = 0
    try:
        from app.services.exposure_service import calculate_population_exposure
        exp = calculate_population_exposure(db)
        high_risk_pop = exp.get("high_risk_total", 0) or 0
        total_pop     = exp.get("total_monitored_population", 0) or 0
    except Exception:
        pass

    return LiveStatsResponse(
        sensor_count=total_sensors,
        active_sensor_count=len(readings),
        average_aqi=avg_aqi,
        max_aqi=max_aqi,
        min_aqi=min_aqi,
        max_aqi_sensor_name=max_sensor,
        aqi_category=_aqi_category(avg_aqi),
        high_risk_population=high_risk_pop,
        total_population=total_pop,
        last_updated=datetime.utcnow(),
        data_freshness_minutes=freshness,
    )
