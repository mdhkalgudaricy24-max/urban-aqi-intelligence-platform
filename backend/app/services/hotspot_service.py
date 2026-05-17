# backend/app/services/hotspot_service.py
"""
Pollution Hotspot Detection Engine.

Algorithm:
  1. Query the most recent AQI reading per sensor (from any source/time).
  2. Filter sensors above the AQI threshold.
  3. Run DBSCAN spatial clustering on their coordinates (haversine metric).
  4. For each cluster, build a polygon (convex hull or buffered point).
  5. Intersect with ward polygons to estimate affected population.
  6. Persist SpatialHotspot records and return as GeoJSON.

Defaults tuned for Bengaluru (5 sensors, ~20 km spread):
  • threshold  = 80  (captures Moderate+ readings)
  • eps_km     = 15  (generous radius to cluster sensors ~10–15 km apart)
  • min_samples = 1  (any isolated high-AQI sensor counts as a hotspot)
"""

import json
import uuid
import logging
import numpy as np
from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import func, text

from app.models.domain import EnvSensor, AqiReading, SpatialHotspot, SpatialWard
from app.schemas.geo import GeoJSONFeatureCollection, GeoJSONFeature

logger = logging.getLogger("Hotspot-Engine")

try:
    from sklearn.cluster import DBSCAN
    _SKLEARN_OK = True
except ImportError:
    _SKLEARN_OK = False
    logger.warning("scikit-learn not installed — hotspot detection disabled.")


# ── Helpers ───────────────────────────────────────────────────────────────────

def _get_latest_per_sensor(db: Session) -> list:
    """
    Retrieve the latest AQI reading for every sensor, regardless of
    is_historical flag, so we always have data for detection.
    """
    sensors = db.query(EnvSensor).all()
    results = []
    for sensor in sensors:
        latest = (
            db.query(AqiReading)
            .filter(AqiReading.sensor_id == sensor.id)
            .order_by(AqiReading.timestamp.desc())
            .first()
        )
        if latest and latest.overall_aqi is not None:
            lon = db.scalar(func.ST_X(sensor.geom))
            lat = db.scalar(func.ST_Y(sensor.geom))
            results.append({
                "sensor_id": sensor.id,
                "name":      sensor.name,
                "aqi":       latest.overall_aqi,
                "lon":       lon,
                "lat":       lat,
            })
    return results


# ── Detection ─────────────────────────────────────────────────────────────────

def detect_pollution_hotspots(
    db: Session,
    threshold:   float = 80.0,
    eps_km:      float = 15.0,
    min_samples: int   = 1,
) -> list:
    """Run DBSCAN hotspot detection and persist results."""
    if not _SKLEARN_OK:
        logger.error("scikit-learn missing — cannot detect hotspots.")
        return []

    all_readings = _get_latest_per_sensor(db)
    if not all_readings:
        logger.info("No sensor readings available for hotspot detection.")
        return []

    above = [r for r in all_readings if r["aqi"] >= threshold]
    if not above:
        logger.info(f"No sensors above AQI threshold {threshold}.")
        return []

    logger.info(f"Hotspot engine: {len(above)}/{len(all_readings)} sensors above threshold {threshold}")

    coords  = np.array([[r["lon"], r["lat"]] for r in above])
    eps_rad = eps_km / 6371.0
    labels  = DBSCAN(
        eps=eps_rad, min_samples=min_samples, metric="haversine"
    ).fit(np.radians(coords)).labels_

    hotspots       = []
    pipeline_run   = str(uuid.uuid4())

    for label in set(labels):
        if label == -1:
            continue

        indices = [i for i, lbl in enumerate(labels) if lbl == label]
        cluster = [above[i] for i in indices]
        avg_aqi = sum(r["aqi"] for r in cluster) / len(cluster)

        # Build geometry: convex hull for 3+ points, buffered point otherwise
        if len(cluster) >= 3:
            pts_wkt = ", ".join(f"{r['lon']} {r['lat']}" for r in cluster)
            geom_expr = func.ST_ConvexHull(
                func.ST_GeomFromText(f"MULTIPOINT({pts_wkt})", 4326)
            )
        else:
            cx = sum(r["lon"] for r in cluster) / len(cluster)
            cy = sum(r["lat"] for r in cluster) / len(cluster)
            # Buffer ~8 km in degrees (~0.07°)
            geom_expr = func.ST_Buffer(
                func.ST_GeomFromText(f"POINT({cx} {cy})", 4326), 0.07
            )

        # Estimate affected population via ward intersection
        try:
            affected_pop = db.query(func.sum(SpatialWard.population_count)).filter(
                func.ST_Intersects(geom_expr, SpatialWard.geom)
            ).scalar() or 0
        except Exception:
            affected_pop = 0

        severity = "Severe" if avg_aqi > 300 else (
            "Very Poor" if avg_aqi > 200 else (
            "Moderate"  if avg_aqi > 100 else "Alert"))

        hs = SpatialHotspot(
            detected_at=datetime.utcnow(),
            geom=geom_expr,
            severity_level=severity,
            affected_population=int(affected_pop),
            pipeline_run_id=pipeline_run,
        )
        db.add(hs)
        hotspots.append(hs)

    db.commit()
    logger.info(f"Hotspot engine complete: {len(hotspots)} clusters detected.")
    return hotspots


# ── GeoJSON export ────────────────────────────────────────────────────────────

def get_hotspots_geojson(db: Session) -> GeoJSONFeatureCollection:
    """Return the 20 most recent hotspot polygons as GeoJSON."""
    results = (
        db.query(
            SpatialHotspot,
            func.ST_AsGeoJSON(SpatialHotspot.geom).label("geometry"),
        )
        .order_by(SpatialHotspot.detected_at.desc())
        .limit(20)
        .all()
    )

    features = []
    for hs, geom_str in results:
        if not geom_str:
            continue
        features.append(GeoJSONFeature(
            geometry=json.loads(geom_str),
            properties={
                "id":                  hs.id,
                "detected_at":         hs.detected_at.isoformat(),
                "severity":            hs.severity_level,
                "affected_population": hs.affected_population,
            },
        ))
    return GeoJSONFeatureCollection(features=features)
