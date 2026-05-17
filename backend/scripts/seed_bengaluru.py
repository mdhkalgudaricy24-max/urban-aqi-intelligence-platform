# backend/scripts/seed_bengaluru.py
"""
Seed script: populates Bengaluru sensors and ward polygons.
Run from the backend/ directory:
    python scripts/seed_bengaluru.py
"""

import os
import sys

# Ensure 'backend/' is on sys.path so 'app.*' resolves correctly
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from sqlalchemy.orm import Session
from geoalchemy2.elements import WKTElement

from app.core.database import SessionLocal
from app.models.domain import EnvSensor, SpatialWard, AqiReading, WeatherReading, AuditLog


SENSORS = [
    {"id": "8118", "name": "Silk Board, Bengaluru",           "lat": 12.9173, "lon": 77.6228},
    {"id": "8116", "name": "Peenya, Bengaluru",               "lat": 13.0270, "lon": 77.5130},
    {"id": "8122", "name": "BTM Layout, Bengaluru",           "lat": 12.9135, "lon": 77.5950},
    {"id": "8119", "name": "Hebbal, Bengaluru",               "lat": 13.0350, "lon": 77.5980},
    {"id": "8123", "name": "Jayanagar 5th Block, Bengaluru",  "lat": 12.9200, "lon": 77.5840},
]

# Approximate ward polygons (close the ring: first == last point)
WARDS = [
    {
        "no": "176",
        "name": "BTM Layout Ward",
        "pop": 45000,
        "coords": "77.58 12.90, 77.61 12.90, 77.61 12.93, 77.58 12.93, 77.58 12.90",
    },
    {
        "no": "191",
        "name": "Singasandra / Silk Board Ward",
        "pop": 52000,
        "coords": "77.61 12.90, 77.64 12.90, 77.64 12.93, 77.61 12.93, 77.61 12.90",
    },
    {
        "no": "10",
        "name": "Peenya Industrial Ward",
        "pop": 38000,
        "coords": "77.50 13.01, 77.53 13.01, 77.53 13.04, 77.50 13.04, 77.50 13.01",
    },
    {
        "no": "83",
        "name": "Hebbal Ward",
        "pop": 42000,
        "coords": "77.58 13.02, 77.62 13.02, 77.62 13.05, 77.58 13.05, 77.58 13.02",
    },
    {
        "no": "156",
        "name": "Jayanagar Ward",
        "pop": 49000,
        "coords": "77.57 12.91, 77.60 12.91, 77.60 12.94, 77.57 12.94, 77.57 12.91",
    },
]


def seed_data():
    db: Session = SessionLocal()
    try:
        print("=== Bengaluru Seed Script ===")
        print("Cleaning dependent data first...")

        # Delete in FK-safe order
        db.query(AqiReading).delete()
        db.query(WeatherReading).delete()
        db.query(AuditLog).delete()
        db.query(EnvSensor).delete()
        db.query(SpatialWard).delete()
        db.commit()

        # ── Seed sensors ──────────────────────────────────────────────────────
        print(f"Seeding {len(SENSORS)} sensors...")
        for s in SENSORS:
            wkt = f"POINT({s['lon']} {s['lat']})"
            db.add(EnvSensor(
                external_source_id=s["id"],
                name=s["name"],
                provider="CPCB / OpenAQ",
                geom=WKTElement(wkt, srid=4326),
            ))

        db.flush()   # get sensor IDs without committing

        # ── Seed wards ────────────────────────────────────────────────────────
        print(f"Seeding {len(WARDS)} wards...")
        for w in WARDS:
            wkt = f"MULTIPOLYGON((({w['coords']})))"
            db.add(SpatialWard(
                ward_no=w["no"],
                ward_name=w["name"],
                population_count=w["pop"],
                area_sqkm=5.2,
                geom=WKTElement(wkt, srid=4326),
            ))

        db.commit()
        print("✓ Database seeding complete!")

    except Exception as e:
        db.rollback()
        print(f"✗ Seeding failed: {e}")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed_data()
