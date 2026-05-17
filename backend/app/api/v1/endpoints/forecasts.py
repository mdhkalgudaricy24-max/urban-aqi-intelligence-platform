# backend/app/api/v1/endpoints/forecasts.py

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from datetime import datetime
from app.core.database import get_db
from app.ml.forecaster import forecaster
from app.schemas.forecasts import SensorForecastResponse
from app.models.domain import EnvSensor

router = APIRouter()

@router.get("/sensor/{sensor_id}", response_model=SensorForecastResponse)
def get_sensor_aqi_forecast(sensor_id: int, db: Session = Depends(get_db)):
    sensor = db.query(EnvSensor).filter(EnvSensor.id == sensor_id).first()
    if not sensor:
        raise HTTPException(status_code=404, detail=f"Sensor ID {sensor_id} not found")
    
    predictions = forecaster.predict_24h(db, sensor_id)
    return {
        "sensor_id": sensor.id,
        "sensor_name": sensor.name,
        "generated_at": datetime.utcnow(),
        "forecast": predictions
    }