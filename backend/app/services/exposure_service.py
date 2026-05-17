# backend/app/services/exposure_service.py

from sqlalchemy.orm import Session
from datetime import datetime
from app.services.geo_service import get_ward_aqi_geojson

def get_cpcb_category(aqi: float) -> str:
    if aqi is None: return "Unknown"
    if aqi <= 50: return "Good"
    if aqi <= 100: return "Satisfactory"
    if aqi <= 200: return "Moderate"
    if aqi <= 300: return "Poor"
    if aqi <= 400: return "Very Poor"
    return "Severe"

def calculate_population_exposure(db: Session):
    ward_geojson = get_ward_aqi_geojson(db)
    breakdown = []
    distribution = {"Good": 0, "Satisfactory": 0, "Moderate": 0, "Poor": 0, "Very Poor": 0, "Severe": 0, "Unknown": 0}
    total_pop = 0
    high_risk_pop = 0

    for feature in ward_geojson.features:
        props = feature.properties
        aqi = props.get('aqi')
        pop = props.get('population', 0)
        category = get_cpcb_category(aqi)
        breakdown.append({"ward_name": props.get('ward_name'), "population": pop, "aqi": aqi, "category": category})
        distribution[category] += pop
        total_pop += pop
        if category in ["Very Poor", "Severe"]: high_risk_pop += pop

    return {
        "timestamp": datetime.utcnow(),
        "total_monitored_population": total_pop,
        "risk_distribution": distribution,
        "high_risk_total": high_risk_pop,
        "ward_breakdown": breakdown
    }