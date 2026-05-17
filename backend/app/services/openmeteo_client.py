# backend/app/services/openmeteo_client.py

import httpx
from typing import Dict, Any

async def fetch_latest_weather(lat: float, lon: float) -> Dict[str, Any] | None:
    """
    Fetch current weather conditions based on Latitude and Longitude.
    """
    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": lat,
        "longitude": lon,
        "current_weather": True,
        "hourly": "temperature_2m,relative_humidity_2m,wind_speed_10m,precipitation,surface_pressure",
        "timezone": "auto"
    }
    
    async with httpx.AsyncClient(timeout=10.0) as client:
        try:
            response = await client.get(url, params=params)
            if response.status_code == 200:
                return response.json()
            else:
                print(f"Open-Meteo API Error {response.status_code}")
                return None
        except Exception as e:
            print(f"Open-Meteo Connection Error: {e}")
            return None