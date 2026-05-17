# backend/app/api/v1/endpoints/exposure.py

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.services import exposure_service
from app.schemas.exposure import ExposureSummary

router = APIRouter()

@router.get("/summary", response_model=ExposureSummary)
def get_exposure_analysis(db: Session = Depends(get_db)):
    return exposure_service.calculate_population_exposure(db)