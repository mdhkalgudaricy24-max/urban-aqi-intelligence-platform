# backend/app/services/openaq_client.py

import httpx
import os
from typing import Dict, Any

OPENAQ_API_KEY = os.getenv("OPENAQ_API_KEY")
HEADERS = {"X-API-Key": OPENAQ_API_KEY} if OPENAQ_API_KEY else {}

async def fetch_latest_openaq_data(location_id: int) -> Dict[str, Any] | None:
    """
    Fetch the latest measurements for a specific sensor using the OpenAQ V3 API.
    """
    url = f"https://api.openaq.org/v3/locations/{location_id}/measurements"
    
    async with httpx.AsyncClient(timeout=10.0) as client:
        try:
            response = await client.get(url, headers=HEADERS, params={"limit": 100})
            if response.status_code == 200:
                return response.json()
            else:
                print(f"OpenAQ API Error {response.status_code} for location {location_id}")
                return None
        except Exception as e:
            print(f"OpenAQ Connection Error: {e}")
            return None