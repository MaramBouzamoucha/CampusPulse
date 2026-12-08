import asyncio
from contextlib import asynccontextmanager
from typing import List
from fastapi import FastAPI, Depends, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import func

from .database import engine, Base, get_db
from .models import SensorReading, Alert
from .schemas import SensorReadingOut, AlertOut
from .mqtt_worker import mqtt_manager

# Création automatique des tables SQLite au démarrage
Base.metadata.create_all(bind=engine)

@asynccontextmanager
async def lifespan(app: FastAPI):
    mqtt_manager.set_event_loop(asyncio.get_running_loop())
    mqtt_manager.start()
    yield
    mqtt_manager.stop()

app = FastAPI(title="CampusPulse API", version="1.0.0", lifespan=lifespan)

# Autoriser les requêtes depuis un frontend local (React, Vue, etc.)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/api/rooms", response_model=List[SensorReadingOut])
def get_latest_rooms_status(db: Session = Depends(get_db)):
    """Retourne le dernier état connu de chaque salle (A101, A102, A103...)."""
    subquery = (
        db.query(SensorReading.room, func.max(SensorReading.id).label("max_id"))
        .group_by(SensorReading.room)
        .subquery()
    )
    latest_readings = (
        db.query(SensorReading)
        .join(subquery, SensorReading.id == subquery.c.max_id)
        .order_by(SensorReading.room)
        .all()
    )
    return latest_readings

@app.get("/api/rooms/{room_id}/history", response_model=List[SensorReadingOut])
def get_room_history(room_id: str, limit: int = 50, db: Session = Depends(get_db)):
    """Retourne l'historique des mesures d'une salle pour les graphiques."""
    readings = (
        db.query(SensorReading)
        .filter(SensorReading.room == room_id.upper())
        .order_by(SensorReading.timestamp.desc())
        .limit(limit)
        .all()
    )
    if not readings:
        raise HTTPException(status_code=404, detail=f"Aucune donnée pour la salle {room_id}")
    return list(reversed(readings))

@app.get("/api/alerts", response_model=List[AlertOut])
def get_recent_alerts(limit: int = 20, db: Session = Depends(get_db)):
    """Retourne les dernières alertes détectées."""
    return db.query(Alert).order_by(Alert.timestamp.desc()).limit(limit).all()

@app.websocket("/ws/live")
async def websocket_endpoint(websocket: WebSocket):
    """Flux temps réel poussant chaque nouvelle mesure MQTT au frontend."""
    await websocket.accept()
    mqtt_manager.ws_connections.add(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        mqtt_manager.ws_connections.discard(websocket)