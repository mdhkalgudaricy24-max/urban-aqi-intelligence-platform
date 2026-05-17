# backend/app/schemas/advisory.py

from pydantic import BaseModel
from typing import List, Optional

class ChatRequest(BaseModel):
    message: str
    sensor_id: Optional[int] = None
    ward_name: Optional[str] = None

class ChatResponse(BaseModel):
    response: str
    sources: List[str]
    context_aqi: Optional[float] = None
    mode: str # "AI-Powered" or "Rule-Based-Fallback"