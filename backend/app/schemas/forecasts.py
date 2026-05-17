# backend/app/schemas/forecasts.py

from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime


class ForecastPoint(BaseModel):
    timestamp:        str
    predicted_aqi:    float
    confidence_upper: Optional[float] = None
    confidence_lower: Optional[float] = None
    confidence_level: str


class SensorForecastResponse(BaseModel):
    sensor_id:    int
    sensor_name:  str
    generated_at: datetime
    forecast:     List[ForecastPoint]
