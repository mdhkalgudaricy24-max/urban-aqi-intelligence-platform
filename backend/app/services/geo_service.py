# backend/app/services/geo_service.py

import json
from sqlalchemy.orm import Session
from sqlalchemy import func, cast
from geoalchemy2.shape import to_shape
from app.models.domain import SpatialWard, EnvSensor, AqiReading
from app.schemas.geo import GeoJSONFeatureCollection, GeoJSONFeature

def get_latest_aqi_subquery(db: Session):
    """Subquery to get the absolute latest reading per sensor."""
    return db.query(
        AqiReading.sensor_id,
        AqiReading.overall_aqi,
        AqiReading.pm2_5,
        AqiReading.pm10,
        AqiReading.timestamp
    ).order_by(
        AqiReading.sensor_id,
        AqiReading.timestamp.desc()
    ).distinct(AqiReading.sensor_id).subquery('latest_aqi')

def get_sensor_geojson(db: Session) -> GeoJSONFeatureCollection:
    """Fetches sensors and their latest AQI as GeoJSON."""
    subq = get_latest_aqi_subquery(db)
    results = db.query(
        EnvSensor,
        func.ST_AsGeoJSON(EnvSensor.geom).label('geometry'),
        subq.c.overall_aqi,
        subq.c.pm2_5,
        subq.c.pm10,
        subq.c.timestamp
    ).outerjoin(subq, EnvSensor.id == subq.c.sensor_id).all()

    features = []
    for sensor, geom_str, aqi, pm25, pm10, ts in results:
        features.append(GeoJSONFeature(
            geometry=json.loads(geom_str),
            properties={
                "id": sensor.id,
                "name": sensor.name,
                "aqi": aqi,
                "pm25": pm25,
                "pm10": pm10,
                "updated_at": ts.isoformat() if ts else None
            }
        ))
    return GeoJSONFeatureCollection(features=features)

def get_ward_aqi_geojson(db: Session) -> GeoJSONFeatureCollection:
    """
    Fetches wards and performs Nearest-Neighbor Interpolation entirely in SQL.
    This fixes the 'can't adapt type WKBElement' error.
    """
    subq = get_latest_aqi_subquery(db)
    
    # We fetch the Wards and use a subquery to find the nearest sensor stats for each
    wards = db.query(
        SpatialWard,
        func.ST_AsGeoJSON(SpatialWard.geom).label('geometry')
    ).all()

    features = []
    for ward, geom_str in wards:
        # We find the nearest sensor for THIS specific ward ID inside the DB
        # This way we pass an Integer (ward.id) instead of a complex Geometry object
        nearest = db.query(
            EnvSensor.id,
            EnvSensor.name,
            subq.c.overall_aqi,
            func.ST_Contains(SpatialWard.geom, EnvSensor.geom).label('is_inside'),
            func.ST_Distance(
                func.Geography(SpatialWard.geom), 
                func.Geography(EnvSensor.geom)
            ).label('dist')
        ).join(subq, EnvSensor.id == subq.c.sensor_id)\
         .filter(SpatialWard.id == ward.id)\
         .order_by(func.ST_Distance(SpatialWard.geom, EnvSensor.geom))\
         .first()

        features.append(GeoJSONFeature(
            geometry=json.loads(geom_str),
            properties={
                "ward_name": ward.ward_name,
                "population": ward.population_count,
                "aqi": nearest.overall_aqi if nearest else None,
                "is_interpolated": not nearest.is_inside if nearest else True,
                "distance_meters": round(nearest.dist, 2) if nearest else None,
                "source_sensor": nearest.name if nearest else "Unknown"
            }
        ))
    return GeoJSONFeatureCollection(features=features)