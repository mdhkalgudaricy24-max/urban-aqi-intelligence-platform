# backend/app/schemas/ingestion.py

from pydantic import BaseModel, field_validator
from typing import Optional
from datetime import datetime

class AQIReadingSchema(BaseModel):
    timestamp: datetime
    pm2_5: Optional[float] = None
    pm10: Optional[float] = None
    no2: Optional[float] = None
    so2: Optional[float] = None
    o3: Optional[float] = None
    co: Optional[float] = None

    @field_validator('pm2_5', 'pm10', 'no2', 'so2', 'o3', 'co', mode='before')
    def prevent_negative_pollutants(cls, v):
        """Converts negative sensor errors into None to preserve data integrity."""
        if v is not None and float(v) < 0:
            return None
        return v

class WeatherReadingSchema(BaseModel):
    timestamp: datetime
    temperature: Optional[float] = None
    humidity: Optional[float] = None
    wind_speed: Optional[float] = None
    rainfall: Optional[float] = None
    pressure: Optional[float] = None