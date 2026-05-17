# backend/app/tasks/scheduler.py
"""
APScheduler background tasks:

  1. run_realtime_pipeline (hourly)
     Fetches live data from OpenAQ v3 + Open-Meteo for all sensors.
     Falls back silently if APIs are unavailable.

  2. generate_demo_readings (every 5 minutes)
     Writes fresh synthetic AQI readings with small random drift so the
     dashboard always shows changing values even without real sensor data.
     These are flagged is_historical=False so they feed live map + hotspots.
"""

import logging
import numpy as np
from datetime import datetime, timedelta
from sqlalchemy import select, func
from sqlalchemy.orm import Session
from apscheduler.schedulers.asyncio import AsyncIOScheduler

from app.core.database import SessionLocal
from app.models.domain import EnvSensor, AqiReading, WeatherReading
from app.services.openaq_client import fetch_latest_openaq_data
from app.services.openmeteo_client import fetch_latest_weather
from app.core.cpcb_aqi import calculate_instantaneous_cpcb_aqi
from app.core.audit import log_audit_event

logger = logging.getLogger("Scheduler")
scheduler = AsyncIOScheduler()

# ── Per-sensor base AQI for synthetic drift ───────────────────────────────────
SENSOR_BASE_AQI = {
    "Silk Board":  132,
    "Peenya":      168,
    "BTM Layout":   82,
    "Hebbal":      112,
    "Jayanagar":    62,
}

def _base_aqi_for(name: str) -> float:
    for key, val in SENSOR_BASE_AQI.items():
        if key.lower() in name.lower():
            return val
    return 90.0


# ── Task 1: Real-time OpenAQ/Open-Meteo pipeline (hourly) ────────────────────

async def run_realtime_pipeline():
    """Fetch live sensor data from external APIs and persist."""
    db: Session = SessionLocal()
    processed = 0
    try:
        rows = db.execute(
            select(
                EnvSensor,
                func.ST_X(EnvSensor.geom).label("lon"),
                func.ST_Y(EnvSensor.geom).label("lat"),
            )
        ).all()

        if not rows:
            logger.info("No sensors in DB — skipping real-time pipeline.")
            return

        for sensor, lon, lat in rows:
            try:
                aqi_raw     = await fetch_latest_openaq_data(sensor.external_source_id)
                weather_raw = await fetch_latest_weather(lat, lon)

                pm25 = None
                if aqi_raw and isinstance(aqi_raw.get("results"), list):
                    for res in aqi_raw["results"]:
                        param = res.get("parameter", {})
                        if isinstance(param, dict) and param.get("name") == "pm25":
                            pm25 = res.get("value")
                            break

                computed_aqi = calculate_instantaneous_cpcb_aqi(pm25=pm25)

                db.add(AqiReading(
                    sensor_id=sensor.id,
                    timestamp=datetime.utcnow(),
                    pm2_5=pm25,
                    overall_aqi=computed_aqi,
                    data_source="OpenAQ_V3_Live",
                    is_historical=False,
                ))

                if weather_raw and "current_weather" in weather_raw:
                    cw      = weather_raw["current_weather"]
                    hourly  = weather_raw.get("hourly", {})
                    humidity = None
                    rh_list = hourly.get("relative_humidity_2m", [])
                    if isinstance(rh_list, list) and rh_list:
                        humidity = rh_list[0]
                    db.add(WeatherReading(
                        sensor_id=sensor.id,
                        timestamp=datetime.utcnow(),
                        temperature=cw.get("temperature"),
                        humidity=humidity,
                        wind_speed=cw.get("windspeed"),
                    ))

                processed += 1
            except Exception as e:
                logger.warning(f"Pipeline error sensor {sensor.id}: {e}")

        db.commit()
        log_audit_event(db, "REALTIME_PIPELINE_RUN", {"status": "Success", "sensors_processed": processed})
        logger.info(f"Real-time pipeline complete — {processed} sensors at {datetime.now().isoformat()}")

    except Exception as e:
        logger.error(f"Pipeline critical failure: {e}")
        db.rollback()
    finally:
        db.close()


# ── Task 2: Demo synthetic readings (every 5 minutes) ────────────────────────

async def generate_demo_readings():
    """
    Writes fresh synthetic AQI readings so the dashboard values drift
    realistically even without real external API access.

    Logic:
      • Takes each sensor's base AQI profile
      • Applies small random drift (±10%) so values change each tick
      • Applies diurnal rush-hour multiplier for realism
      • Writes one AqiReading per sensor with is_historical=False
    """
    db: Session = SessionLocal()
    try:
        sensors = db.query(EnvSensor).all()
        if not sensors:
            return

        rng   = np.random.default_rng(seed=int(datetime.utcnow().timestamp()) % 100_000)
        now   = datetime.utcnow()
        local_hour = (now.hour + 5) % 24   # rough IST
        rush_active = local_hour in {7, 8, 9, 17, 18, 19}

        for sensor in sensors:
            base    = _base_aqi_for(sensor.name)
            drift   = rng.uniform(-0.10, 0.10)          # ±10%
            rush    = rng.uniform(1.20, 1.35) if rush_active else 1.0
            aqi_val = round(max(10.0, base * rush * (1 + drift)), 2)

            db.add(AqiReading(
                sensor_id=sensor.id,
                timestamp=now,
                pm2_5=round(aqi_val * 0.60, 2),
                pm10=round(aqi_val * 0.90, 2),
                overall_aqi=aqi_val,
                data_source="Synthetic_Demo",
                is_historical=False,
            ))

        db.commit()
        logger.info(f"Demo readings generated for {len(sensors)} sensors.")

    except Exception as e:
        logger.warning(f"Demo readings failed: {e}")
        db.rollback()
    finally:
        db.close()


# ── Scheduler startup ─────────────────────────────────────────────────────────

def start_scheduler():
    """Register and start all background jobs."""
    if not scheduler.running:
        scheduler.add_job(
            run_realtime_pipeline,
            "interval",
            hours=1,
            id="realtime_pipeline",
            replace_existing=True,
        )
        scheduler.add_job(
            generate_demo_readings,
            "interval",
            minutes=5,
            id="demo_readings",
            replace_existing=True,
            next_run_time=datetime.now(),   # run immediately on startup
        )
        scheduler.start()
        logger.info("APScheduler started — real-time pipeline (1h) + demo readings (5min) active.")
