# backend/app/schemas/exposure.py

from pydantic import BaseModel
from typing import List, Dict, Optional
from datetime import datetime


class WardExposure(BaseModel):
    ward_name:  str
    population: int
    aqi:        Optional[float] = None   # ← fixed: nullable when no sensor nearby
    category:   str


class ExposureSummary(BaseModel):
    timestamp:                  datetime
    total_monitored_population: int
    risk_distribution:          Dict[str, int]   # {"Good": 50000, "Moderate": 30000, ...}
    high_risk_total:            int               # sum of Very Poor + Severe
    ward_breakdown:             List[WardExposure]
