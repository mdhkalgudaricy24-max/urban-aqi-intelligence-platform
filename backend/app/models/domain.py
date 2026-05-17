# backend/app/models/domain.py
from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, ForeignKey, JSON
from sqlalchemy.orm import relationship
from geoalchemy2 import Geometry
from datetime import datetime
from app.core.database import Base


class SpatialWard(Base):
    __tablename__ = 'spatial_wards'
    id               = Column(Integer, primary_key=True, index=True)
    ward_no          = Column(String, unique=True, index=True)
    ward_name        = Column(String, index=True)
    population_count = Column(Integer, nullable=False)
    area_sqkm        = Column(Float, nullable=True)
    geom             = Column(Geometry('MULTIPOLYGON', srid=4326), nullable=False)


class EnvSensor(Base):
    __tablename__ = 'env_sensors'
    id                 = Column(Integer, primary_key=True, index=True)
    external_source_id = Column(String, unique=True, index=True)
    name               = Column(String)
    provider           = Column(String)
    geom               = Column(Geometry('POINT', srid=4326), nullable=False)

    aqi_readings     = relationship("AqiReading",     back_populates="sensor")
    weather_readings = relationship("WeatherReading",  back_populates="sensor")


class AqiReading(Base):
    __tablename__ = 'aqi_readings'
    id           = Column(Integer, primary_key=True, index=True)
    sensor_id    = Column(Integer, ForeignKey('env_sensors.id'), nullable=False)
    timestamp    = Column(DateTime, index=True, nullable=False)
    pm2_5        = Column(Float, nullable=True)
    pm10         = Column(Float, nullable=True)
    no2          = Column(Float, nullable=True)   # ← added to match migration
    so2          = Column(Float, nullable=True)   # ← added to match migration
    o3           = Column(Float, nullable=True)   # ← added to match migration
    co           = Column(Float, nullable=True)   # ← added to match migration
    overall_aqi  = Column(Float, index=True, nullable=True)
    data_source  = Column(String, nullable=True)
    is_historical = Column(Boolean, default=False)

    sensor = relationship("EnvSensor", back_populates="aqi_readings")


class WeatherReading(Base):
    __tablename__ = 'weather_readings'
    id          = Column(Integer, primary_key=True, index=True)
    sensor_id   = Column(Integer, ForeignKey('env_sensors.id'), nullable=False)
    timestamp   = Column(DateTime, index=True, nullable=False)
    temperature = Column(Float, nullable=True)
    humidity    = Column(Float, nullable=True)
    wind_speed  = Column(Float, nullable=True)   # ← added to match migration
    rainfall    = Column(Float, nullable=True)   # ← added to match migration
    pressure    = Column(Float, nullable=True)   # ← added to match migration

    sensor = relationship("EnvSensor", back_populates="weather_readings")


class MlForecast(Base):
    __tablename__ = 'ml_forecasts'
    id               = Column(Integer, primary_key=True, index=True)
    sensor_id        = Column(Integer, ForeignKey('env_sensors.id'), nullable=False)
    generated_at     = Column(DateTime, default=datetime.utcnow)
    target_timestamp = Column(DateTime, index=True, nullable=False)
    predicted_aqi    = Column(Float, nullable=False)
    model_version    = Column(String, nullable=False)


class SpatialHotspot(Base):
    __tablename__ = 'spatial_hotspots'
    id                  = Column(Integer, primary_key=True, index=True)
    detected_at         = Column(DateTime, default=datetime.utcnow, index=True)
    geom                = Column(Geometry('POLYGON', srid=4326), nullable=False)
    severity_level      = Column(String)
    affected_population = Column(Integer)
    pipeline_run_id     = Column(String, nullable=False)


class AuditLog(Base):
    __tablename__ = 'audit_logs'
    id          = Column(Integer, primary_key=True, index=True)
    action_type = Column(String, index=True, nullable=False)
    timestamp   = Column(DateTime, default=datetime.utcnow)
    details     = Column(JSON, nullable=False)
