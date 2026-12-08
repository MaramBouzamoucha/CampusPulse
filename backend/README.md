# CampusPulse – Backend API & Ingestion MQTT

Service backend central du système **CampusPulse (Smart Classroom IoT Monitoring)**. Il assure la collecte en temps réel des données environnementales depuis le broker MQTT, leur normalisation, la détection automatique d'anomalies énergétiques ou thermiques, ainsi que leur exposition via une API REST et un flux WebSocket.

---

## Fonctionnalités principales

- **Ingestion MQTT sécurisée (TLS)** : Abonnement au topic générique `campuspulse/rooms/+/data` sur `broker.hivemq.com:8883`.
- **Normalisation multi-sources** : Harmonisation automatique des charges utiles JSON provenant de l'ESP32 Wokwi (`roomId`, `light`) et du simulateur Python (`room`, `luminosity`).
- **Persistance des données** : Enregistrement continu des relevés et des alertes dans une base relationnelle SQLite (`campuspulse.db`) via SQLAlchemy.
- **Moteur d'alertes intelligentes** :
  - `GASPILLAGE_ENERGIE` : Éclairage ou ventilation actif(s) alors qu'aucune présence n'est détectée (`presence: false`).
  - `TEMPERATURE_ELEVEE` : Température supérieure à `28.0 °C`.
- **API REST & Temps réel** : Documentation interactive Swagger UI et diffusion instantanée des mesures vers un tableau de bord via WebSocket (`/ws/live`).

---

## Technologies utilisées

- **Python 3**
- **FastAPI** & **Uvicorn** (Serveur web asynchrone & WebSockets)
- **Paho MQTT** (`2.1.0`, client MQTT over TLS)
- **SQLAlchemy** & **SQLite** (ORM et stockage local)
- **Pydantic** (`2.9.2`, validation et normalisation des schémas JSON)

---

## Structure du dossier

```text
backend/
├── app/
│   ├── __init__.py       # Initialisation du package Python
│   ├── database.py       # Connexion SQLite et gestion des sessions SQLAlchemy
│   ├── models.py         # Modèles de tables (SensorReading, Alert)
│   ├── schemas.py        # Validation et alias Pydantic (Wokwi / Python)
│   ├── mqtt_worker.py    # Client MQTT TLS, règles d'alertes et diffusion WS
│   └── main.py           # Point d'entrée FastAPI, routes REST et WebSocket
├── requirements.txt      # Dépendances Python
└── README.md             # Documentation du backend
```

---

## Installation et démarrage

### 1. Accéder au dossier backend
```bash
cd backend
```

### 2. Créer et activer l'environnement virtuel

**Windows (PowerShell) :**
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**Windows (Invite de commandes / CMD) :**
```cmd
python -m venv .venv
.\.venv\Scripts\activate
```

**Linux / macOS :**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Installer les dépendances
```bash
pip install -r requirements.txt
```

### 4. Lancer le serveur API
```bash
uvicorn app.main:app --reload --port 8000
```

Dès le démarrage, le serveur se connecte au broker HiveMQ (`port 8883`) et crée automatiquement la base de données locale `campuspulse.db`.

---

## Endpoints de l'API

Une fois le serveur démarré, la documentation interactive Swagger est accessible à l'adresse : **`http://127.0.0.1:8000/docs`**

| Méthode / Protocole | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/rooms` | Retourne le dernier état connu de chaque salle (`A101`, `A102`, `A103`...). |
| `GET` | `/api/rooms/{room_id}/history` | Retourne l'historique chronologique d'une salle (paramètre `limit`, défaut `50`). |
| `GET` | `/api/alerts` | Liste les dernières alertes détectées (paramètre `limit`, défaut `20`). |
| `WS` | `/ws/live` | Flux WebSocket poussant chaque nouvelle mesure et alerte en temps réel. |