# backend/app/api/v1/endpoints/advisory.py
"""
Advisory chatbot endpoint.

POST /api/v1/advisory/ask
  Body: { "message": "...", "sensor_id": null }

Returns:
  { "response": "...", "sources": [...], "context_aqi": 132.4, "mode": "Ollama-llama3.2" }

GET /api/v1/advisory/status
  Returns current AI tier availability (Ollama / OpenAI / Rule-Based).
"""

import os
import httpx
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from pydantic import BaseModel

from app.core.database import get_db
from app.rag.advisory_service import advisory_engine
from app.schemas.advisory import ChatRequest, ChatResponse

router = APIRouter()


class AdvisoryStatusResponse(BaseModel):
    ollama_available: bool
    ollama_model:     str
    ollama_url:       str
    openai_available: bool
    active_tier:      str


@router.post("/ask", response_model=ChatResponse)
def chat_with_advisor(req: ChatRequest, db: Session = Depends(get_db)):
    return advisory_engine.generate_advisory(
        db, user_query=req.message, sensor_id=req.sensor_id
    )


@router.get("/status", response_model=AdvisoryStatusResponse)
def get_advisory_status():
    """Lightweight probe — checks Ollama with a 2 s timeout."""
    ollama_url   = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    ollama_model = os.getenv("OLLAMA_MODEL",    "llama3.2")
    openai_key   = os.getenv("OPENAI_API_KEY",  "")

    ollama_ok = False
    try:
        r = httpx.get(f"{ollama_url}/api/tags", timeout=2.0)
        ollama_ok = (r.status_code == 200)
    except Exception:
        pass

    openai_ok = bool(openai_key)
    active    = (
        f"Ollama ({ollama_model})" if ollama_ok else
        "OpenAI GPT-4o"           if openai_ok else
        "CPCB Rule-Based"
    )
    return AdvisoryStatusResponse(
        ollama_available=ollama_ok,
        ollama_model=ollama_model,
        ollama_url=ollama_url,
        openai_available=openai_ok,
        active_tier=active,
    )
