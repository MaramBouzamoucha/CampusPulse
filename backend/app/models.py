from datetime import datetime, timezone
from sqlalchemy import Column, Integer, Float, String, Boolean, DateTime
from .database import Base

class SensorReading(Base):
    __tablename__ = "sensor_readings"

    id = Column(Integer, primary_key=True, index=True)
    room = Column(String, index=True, nullable=False)
    temperature = Column(Float, nullable=False)
    humidity = Column(Float, nullable=False)
    presence = Column(Boolean, nullable=False)
    luminosity = Column(Float, nullable=False)
    lighting = Column(Boolean, nullable=False)
    ventilation = Column(Boolean, nullable=False)
    timestamp = Column(DateTime, default=lambda: datetime.now(timezone.utc), index=True)

class Alert(Base):
    __tablename__ = "alerts"

    id = Column(Integer, primary_key=True, index=True)
    room = Column(String, index=True, nullable=False)
    alert_type = Column(String, nullable=False)  # ex: GASPILLAGE_ENERGIE, TEMPERATURE_ELEVEE
    message = Column(String, nullable=False)
    timestamp = Column(DateTime, default=lambda: datetime.now(timezone.utc))