# backend/app/api/v1/endpoints/geo.py
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.schemas.geo import GeoJSONFeatureCollection
from app.services import geo_service

router = APIRouter()

@router.get("/wards", response_model=GeoJSONFeatureCollection)
def get_wards(db: Session = Depends(get_db)):
    try:
        return geo_service.get_ward_aqi_geojson(db)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/sensors", response_model=GeoJSONFeatureCollection)
def get_sensors(db: Session = Depends(get_db)):
    try:
        return geo_service.get_sensor_geojson(db)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))