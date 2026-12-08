from datetime import datetime
from pydantic import BaseModel, Field, AliasChoices

class TelemetryPayload(BaseModel):
    room: str = Field(validation_alias=AliasChoices("room", "roomId"))
    temperature: float
    humidity: float
    presence: bool
    luminosity: float = Field(validation_alias=AliasChoices("luminosity", "light"))
    lighting: bool
    ventilation: bool

class SensorReadingOut(BaseModel):
    id: int
    room: str
    temperature: float
    humidity: float
    presence: bool
    luminosity: float
    lighting: bool
    ventilation: bool
    timestamp: datetime

    class Config:
        from_attributes = True

class AlertOut(BaseModel):
    id: int
    room: str
    alert_type: str
    message: str
    timestamp: datetime

    class Config:
        from_attributes = True