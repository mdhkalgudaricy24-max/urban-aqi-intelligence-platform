# backend/app/ml/forecaster.py
"""
AQI Forecaster — XGBoost model with realistic statistical mock fallback.

When trained model file exists at app/ml/models/xgboost_aqi_v1.json:
  → Uses XGBoost inference on last-known PM2.5/PM10/weather features.

Otherwise:
  → Generates a 24-hour statistical forecast using:
     • Sensor-specific base AQI (from profile dict)
     • Diurnal rush-hour multipliers (Bengaluru traffic patterns)
     • Gaussian noise for natural variation
     • Damped mean-reversion over forecast horizon
     • ±confidence bounds widening with horizon
"""

import os
import logging
import numpy as np
from datetime import datetime, timedelta
from typing import List, Optional
from sqlalchemy.orm import Session

from app.models.domain import AqiReading, WeatherReading, EnvSensor

logger = logging.getLogger("AQI-Forecaster")

# ── Optional XGBoost ────────────────────────────────────────────────────────
try:
    import xgboost as xgb
    _XGB_OK = True
except ImportError:
    _XGB_OK = False
    logger.info("xgboost not installed — using statistical forecast.")

MODEL_PATH = os.path.join(os.path.dirname(__file__), "models", "xgboost_aqi_v1.json")

SENSOR_BASE: dict[str, float] = {
    "Silk Board":  132.0,
    "Peenya":      168.0,
    "BTM Layout":   82.0,
    "Hebbal":      112.0,
    "Jayanagar":    62.0,
}
RUSH_HOURS = {7, 8, 9, 17, 18, 19}


def _base_for(name: str) -> float:
    for key, val in SENSOR_BASE.items():
        if key.lower() in (name or "").lower():
            return val
    return 90.0


class AQIForecaster:
    def __init__(self):
        self.model = None
        os.makedirs(os.path.dirname(MODEL_PATH), exist_ok=True)
        if _XGB_OK and os.path.exists(MODEL_PATH):
            try:
                self.model = xgb.Booster()
                self.model.load_model(MODEL_PATH)
                logger.info("XGBoost model loaded.")
            except Exception as e:
                logger.warning(f"XGBoost load failed: {e}")

    # ── XGBoost path ────────────────────────────────────────────────────────

    def _xgb_forecast(
        self,
        latest_aqi: AqiReading,
        latest_weather: Optional[WeatherReading],
    ) -> Optional[List[dict]]:
        if not (self.model and latest_aqi):
            return None
        try:
            import pandas as pd
            features = pd.DataFrame([{
                "pm2_5_lag1":  latest_aqi.pm2_5    or 0.0,
                "pm10_lag1":   latest_aqi.pm10     or 0.0,
                "temp":        getattr(latest_weather, "temperature", None) or 25.0,
                "humidity":    getattr(latest_weather, "humidity",    None) or 50.0,
                "wind_speed":  getattr(latest_weather, "wind_speed",  None) or 10.0,
                "hour":        datetime.utcnow().hour,
                "day_of_week": datetime.utcnow().weekday(),
            }])
            base = float(self.model.predict(xgb.DMatrix(features))[0])
            return self._extrapolate(base, source="XGBoost")
        except Exception as e:
            logger.warning(f"XGBoost inference error: {e}")
            return None

    def _extrapolate(self, base: float, source: str) -> List[dict]:
        """Simple sinusoidal drift from a base prediction."""
        rng = np.random.default_rng(seed=int(datetime.utcnow().timestamp()) % 1_000_000)
        now = datetime.utcnow()
        return [
            {
                "timestamp":        (now + timedelta(hours=i)).isoformat(),
                "predicted_aqi":    round(max(10.0, base + np.sin(i * 0.45) * 9 + rng.normal(0, 2)), 2),
                "confidence_upper": round(max(10.0, base + np.sin(i * 0.45) * 9 + 12 + i * 0.4), 2),
                "confidence_lower": round(max(10.0, base + np.sin(i * 0.45) * 9 - 12 - i * 0.4), 2),
                "confidence_level": source,
            }
            for i in range(1, 25)
        ]

    # ── Statistical mock path ───────────────────────────────────────────────

    def _mock_forecast(
        self,
        base: float,
        sensor_name: str,
    ) -> List[dict]:
        """
        Realistic 24-hour forecast using:
          • sensor-specific base AQI
          • diurnal rush-hour multipliers (Bengaluru pattern)
          • damped mean-reversion (AQI drifts toward city mean ~90 over 24h)
          • Gaussian noise with widening uncertainty
        """
        rng = np.random.default_rng(seed=int(datetime.utcnow().timestamp()) % 1_000_000)
        now = datetime.utcnow()
        CITY_MEAN = 90.0
        results   = []

        current = base
        for i in range(1, 25):
            ts         = now + timedelta(hours=i)
            local_hour = (ts.hour + 5) % 24       # rough IST
            rush_mult  = 1.25 if local_hour in RUSH_HOURS else 1.0
            # Mean-revert 5% per hour toward city average
            reverted   = current + 0.05 * (CITY_MEAN - current)
            noise      = rng.normal(0, 4 + i * 0.3)   # uncertainty grows with horizon
            predicted  = round(max(10.0, reverted * rush_mult + noise), 2)
            band       = round(8 + i * 0.5, 2)

            results.append({
                "timestamp":        ts.isoformat(),
                "predicted_aqi":    predicted,
                "confidence_upper": round(predicted + band, 2),
                "confidence_lower": round(max(10.0, predicted - band), 2),
                "confidence_level": "Statistical",
            })
            current = predicted

        return results

    # ── Public API ──────────────────────────────────────────────────────────

    def predict_24h(self, db: Session, sensor_id: int) -> List[dict]:
        sensor = db.query(EnvSensor).filter(EnvSensor.id == sensor_id).first()
        latest_aqi = (
            db.query(AqiReading)
            .filter(AqiReading.sensor_id == sensor_id)
            .order_by(AqiReading.timestamp.desc())
            .first()
        )
        latest_weather = (
            db.query(WeatherReading)
            .filter(WeatherReading.sensor_id == sensor_id)
            .order_by(WeatherReading.timestamp.desc())
            .first()
        )

        # XGBoost first
        result = self._xgb_forecast(latest_aqi, latest_weather)
        if result:
            return result

        # Statistical fallback
        base = (
            latest_aqi.overall_aqi
            if latest_aqi and latest_aqi.overall_aqi
            else _base_for(sensor.name if sensor else "")
        )
        return self._mock_forecast(base, sensor.name if sensor else "")


forecaster = AQIForecaster()
