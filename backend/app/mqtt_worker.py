import json
import asyncio
import paho.mqtt.client as mqtt
from .database import SessionLocal
from .models import SensorReading, Alert
from .schemas import TelemetryPayload

BROKER = "broker.hivemq.com"
PORT = 8883
TOPIC = "campuspulse/rooms/+/data"

class MQTTManager:
    def __init__(self):
        self.client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
        self.client.tls_set()  # Active TLS pour le port 8883
        self.client.on_connect = self._on_connect
        self.client.on_message = self._on_message
        self.ws_connections = set()
        self.loop = None

    def set_event_loop(self, loop):
        self.loop = loop

    def _on_connect(self, client, userdata, flags, reason_code, properties):
        if reason_code == 0:
            print(f"[MQTT] Connecté à {BROKER}:{PORT} (TLS)")
            client.subscribe(TOPIC)
            print(f"[MQTT] Abonné au topic : {TOPIC}")
        else:
            print(f"[MQTT] Échec de connexion, code : {reason_code}")

    def _on_message(self, client, userdata, msg):
        try:
            raw_data = json.loads(msg.payload.decode("utf-8"))
            payload = TelemetryPayload(**raw_data)
            self._process_data(payload)
        except Exception as e:
            print(f"[MQTT] Erreur de traitement sur {msg.topic} : {e}")

    def _process_data(self, data: TelemetryPayload):
        db = SessionLocal()
        try:
            # 1. Sauvegarde de la mesure
            reading = SensorReading(**data.model_dump())
            db.add(reading)

            # 2. Détection d'anomalies intelligentes
            alerts_triggered = []
            if not data.presence and (data.lighting or data.ventilation):
                equipments = []
                if data.lighting:
                    equipments.append("éclairage")
                if data.ventilation:
                    equipments.append("ventilation")
                alert = Alert(
                    room=data.room,
                    alert_type="GASPILLAGE_ENERGIE",
                    message=f"Salle {data.room} vide mais {' et '.join(equipments)} actif(s)."
                )
                db.add(alert)
                alerts_triggered.append(alert.message)

            if data.temperature > 28.0:
                alert = Alert(
                    room=data.room,
                    alert_type="TEMPERATURE_ELEVEE",
                    message=f"Température élevée en salle {data.room} : {data.temperature} °C."
                )
                db.add(alert)
                alerts_triggered.append(alert.message)

            db.commit()
            db.refresh(reading)

            # 3. Diffusion WebSocket en temps réel vers le frontend
            if self.loop and self.ws_connections:
                ws_message = json.dumps({
                    "type": "telemetry",
                    "data": {
                        **data.model_dump(),
                        "timestamp": reading.timestamp.isoformat()
                    },
                    "alerts": alerts_triggered
                })
                asyncio.run_coroutine_threadsafe(self._broadcast(ws_message), self.loop)

        finally:
            db.close()

    async def _broadcast(self, message: str):
        disconnected = set()
        for ws in self.ws_connections:
            try:
                await ws.send_text(message)
            except Exception:
                disconnected.add(ws)
        self.ws_connections -= disconnected

    def start(self):
        self.client.connect(BROKER, PORT, keepalive=60)
        self.client.loop_start()

    def stop(self):
        self.client.loop_stop()
        self.client.disconnect()

mqtt_manager = MQTTManager()