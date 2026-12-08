import streamlit as st
import requests
import pandas as pd
import plotly.express as px
from datetime import datetime

# =========================================
# CONFIGURATION
# =========================================

API_URL = "http://127.0.0.1:8000"

st.set_page_config(
    page_title="CampusPulse | Smart Campus",
    page_icon="🏫",
    layout="wide",
    initial_sidebar_state="expanded"
)

# =========================================
# DESIGN CSS
# =========================================

st.markdown("""
<style>
    .stApp {
        background: #f4f7fc;
    }

    [data-testid="stSidebar"] {
        background: #14213d;
    }

    [data-testid="stSidebar"] * {
        color: white !important;
    }

    .main-title {
        color: #172b4d;
        font-size: 32px;
        font-weight: 800;
    }

    .subtitle {
        color: #718096;
        font-size: 14px;
    }

    .section-title {
        color: #172b4d;
        font-size: 21px;
        font-weight: 700;
        margin-top: 15px;
    }

    div[data-testid="stMetric"] {
        background: white;
        border: 1px solid #e6ebf2;
        padding: 18px;
        border-radius: 14px;
        box-shadow: 0 3px 12px rgba(30, 50, 80, 0.04);
    }

    .room-card {
        background: white;
        border: 1px solid #e6ebf2;
        border-radius: 15px;
        padding: 18px;
        margin-bottom: 12px;
    }

    .room-name {
        color: #243b64;
        font-size: 19px;
        font-weight: 800;
    }

    .stTabs [data-baseweb="tab-list"] {
        gap: 20px;
    }

    footer {
        visibility: hidden;
    }
</style>
""", unsafe_allow_html=True)


# =========================================
# API FUNCTIONS
# =========================================

def api_get(endpoint, params=None):
    try:
        response = requests.get(
            f"{API_URL}{endpoint}",
            params=params,
            timeout=5
        )
        response.raise_for_status()
        return response.json()
    except requests.RequestException:
        return None


def get_rooms():
    data = api_get("/api/rooms")
    if isinstance(data, dict):
        for key in ("rooms", "data", "items"):
            if isinstance(data.get(key), list):
                return data[key]
    return data


def get_alerts():
    data = api_get("/api/alerts", {"limit": 20})
    if isinstance(data, dict):
        for key in ("alerts", "data", "items"):
            if isinstance(data.get(key), list):
                return data[key]
    return data if isinstance(data, list) else []


def get_history(room_id):
    data = api_get(
        f"/api/rooms/{room_id}/history",
        {"limit": 50}
    )
    if isinstance(data, dict):
        for key in ("history", "data", "items"):
            if isinstance(data.get(key), list):
                return data[key]
    return data if isinstance(data, list) else []


def format_time(value):
    if not value:
        return "Non disponible"

    try:
        return pd.to_datetime(value).strftime("%d/%m/%Y %H:%M:%S")
    except (ValueError, TypeError):
        return str(value)


def get_room_key(room):
    for key in ("room", "room_id", "id", "name"):
        if room.get(key):
            return str(room[key])
    return ""


# =========================================
# SIDEBAR
# =========================================

st.sidebar.markdown("# 🏫 CampusPulse")
st.sidebar.caption("SMART CAMPUS MONITORING")

st.sidebar.divider()

page = st.sidebar.radio(
    "NAVIGATION",
    [
        "🏠 Vue générale",
        "🏢 Surveillance des salles",
        "📈 Historique",
        "🚨 Alertes"
    ]
)

st.sidebar.divider()

st.sidebar.markdown("### 📡 Connexion")
st.sidebar.caption(f"Backend : `{API_URL}`")

st.sidebar.markdown("---")
st.sidebar.caption("CampusPulse © 2026")
st.sidebar.caption("IoT Smart Campus Project")


# =========================================
# HEADER
# =========================================

st.markdown(
    '<div class="main-title">CampusPulse Dashboard</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="subtitle">Plateforme intelligente de surveillance des salles universitaires</div>',
    unsafe_allow_html=True
)

st.write("")


# =========================================
# MAIN DASHBOARD
# =========================================

@st.fragment(run_every="3s")
def dashboard():

    rooms = get_rooms()
    alerts = get_alerts()

    if rooms is None:
        st.sidebar.error("API indisponible")
        st.error(
            f"Impossible de contacter le backend sur `{API_URL}`. "
            "Vérifie que le serveur Node.js est lancé."
        )
        return

    st.sidebar.success("API : connectée")

    rooms_by_id = {
        get_room_key(room): room
        for room in rooms
        if get_room_key(room)
    }

    # Utilise les identifiants reçus ou A101/A102/A103 par défaut
    default_ids = ["A101", "A102", "A103"]
    room_ids = default_ids if any(r in rooms_by_id for r in default_ids) else list(rooms_by_id.keys())
    if not room_ids:
        room_ids = default_ids

    active_rooms = len(rooms_by_id)
    present_rooms = sum(
        1 for room in rooms_by_id.values() if room.get("presence")
    )

    # -------------------------------------
    # PAGE VUE GENERALE
    # -------------------------------------

    if page == "🏠 Vue générale":

        st.markdown(
            '<div class="section-title">Vue générale</div>',
            unsafe_allow_html=True
        )

        c1, c2, c3, c4 = st.columns(4)

        c1.metric("🏫 Salles configurées", str(len(room_ids)))
        c2.metric("📡 Salles avec données", active_rooms)
        c3.metric("👥 Salles occupées", present_rooms)
        c4.metric("🚨 Alertes actives", len(alerts))

        st.write("")

        st.markdown(
            '<div class="section-title">État des salles</div>',
            unsafe_allow_html=True
        )

        columns = st.columns(max(len(room_ids), 1))

        for index, room_id in enumerate(room_ids):

            with columns[index]:

                data = rooms_by_id.get(room_id)

                st.markdown(
                    f'<div class="room-card"><div class="room-name">📍 {room_id}</div></div>',
                    unsafe_allow_html=True
                )

                if data is None:
                    st.warning("Aucune donnée reçue")
                    continue

                temp = data.get("temperature")
                hum = data.get("humidity")
                lum = data.get("luminosity")

                st.metric(
                    "🌡️ Température",
                    f"{float(temp):.1f} °C" if temp is not None else "—"
                )

                st.metric(
                    "💧 Humidité",
                    f"{float(hum):.1f} %" if hum is not None else "—"
                )

                st.metric(
                    "💡 Luminosité",
                    f"{float(lum):.0f} lux" if lum is not None else "—"
                )

                if data.get("presence"):
                    st.success("👤 Présence détectée")
                else:
                    st.info("🚪 Salle vide")

                equip1, equip2 = st.columns(2)

                with equip1:
                    if data.get("lighting"):
                        st.success("💡 Éclairage ON")
                    else:
                        st.warning("💡 Éclairage OFF")

                with equip2:
                    if data.get("ventilation"):
                        st.success("🌬️ Ventilation ON")
                    else:
                        st.warning("🌬️ Ventilation OFF")

                st.caption(
                    f"Dernière mesure : {format_time(data.get('timestamp'))}"
                )

        st.write("")

        st.markdown(
            '<div class="section-title">Dernières alertes</div>',
            unsafe_allow_html=True
        )

        if alerts:
            for alert in alerts[:5]:
                st.warning(
                    f"**{alert.get('room', 'Salle')} — {alert.get('alert_type', 'Alerte')}**  \n"
                    f"{alert.get('message', '')}  \n"
                    f"🕒 {format_time(alert.get('timestamp'))}"
                )
        else:
            st.success("Aucune alerte détectée.")

    # -------------------------------------
    # PAGE SURVEILLANCE
    # -------------------------------------

    elif page == "🏢 Surveillance des salles":

        st.markdown(
            '<div class="section-title">Surveillance détaillée</div>',
            unsafe_allow_html=True
        )

        selected = st.selectbox(
            "Sélectionner une salle",
            room_ids
        )

        data = rooms_by_id.get(selected)

        if data is None:
            st.warning("Aucune mesure disponible.")
            return

        temp = data.get("temperature")
        hum = data.get("humidity")
        lum = data.get("luminosity")

        c1, c2, c3 = st.columns(3)

        c1.metric("Température", f"{float(temp):.1f} °C" if temp is not None else "—")
        c2.metric("Humidité", f"{float(hum):.1f} %" if hum is not None else "—")
        c3.metric("Luminosité", f"{float(lum):.0f} lux" if lum is not None else "—")

        st.subheader("Équipements")

        c1, c2 = st.columns(2)

        with c1:
            st.write("Éclairage")
            st.write("🟢 Activé" if data.get("lighting") else "🟠 Désactivé")

        with c2:
            st.write("Ventilation")
            st.write("🟢 Activée" if data.get("ventilation") else "🟠 Désactivée")

        st.subheader("Occupation")
        st.write("👤 Présence détectée" if data.get("presence") else "🚪 Salle vide")

        st.caption(
            f"Dernière mesure : {format_time(data.get('timestamp'))}"
        )

    # -------------------------------------
    # PAGE HISTORIQUE
    # -------------------------------------

    elif page == "📈 Historique":

        st.markdown(
            '<div class="section-title">Historique des mesures</div>',
            unsafe_allow_html=True
        )

        selected = st.selectbox(
            "Choisir une salle",
            room_ids
        )

        history = get_history(selected)

        if not history:
            st.info("Aucun historique disponible.")
            return

        df = pd.DataFrame(history)

        if "timestamp" in df.columns:
            df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")
            df = df.sort_values("timestamp")

        if "temperature" in df.columns and "timestamp" in df.columns:
            st.subheader("🌡️ Évolution de la température")
            fig_temp = px.line(
                df,
                x="timestamp",
                y="temperature",
                markers=True,
                labels={"timestamp": "Date", "temperature": "Température (°C)"},
                template="plotly_white"
            )
            fig_temp.update_traces(line=dict(width=3))
            fig_temp.update_layout(height=350, margin=dict(l=10, r=10, t=20, b=10))
            st.plotly_chart(fig_temp, use_container_width=True)

        if "humidity" in df.columns and "timestamp" in df.columns:
            st.subheader("💧 Évolution de l'humidité")
            fig_humidity = px.line(
                df,
                x="timestamp",
                y="humidity",
                markers=True,
                labels={"timestamp": "Date", "humidity": "Humidité (%)"},
                template="plotly_white"
            )
            fig_humidity.update_traces(line=dict(width=3))
            fig_humidity.update_layout(height=350, margin=dict(l=10, r=10, t=20, b=10))
            st.plotly_chart(fig_humidity, use_container_width=True)

        st.subheader("📋 Dernières mesures")
        st.dataframe(
            df.sort_values("timestamp", ascending=False) if "timestamp" in df.columns else df,
            use_container_width=True,
            hide_index=True
        )

    # -------------------------------------
    # PAGE ALERTES
    # -------------------------------------

    elif page == "🚨 Alertes":

        st.markdown(
            '<div class="section-title">Centre des alertes</div>',
            unsafe_allow_html=True
        )

        st.metric("Nombre d'alertes", len(alerts))

        if not alerts:
            st.success("Aucune alerte détectée.")
        else:
            for alert in alerts:
                st.warning(
                    f"### 🚨 {alert.get('room', 'Salle')} — "
                    f"{alert.get('alert_type', 'Alerte')}\n\n"
                    f"{alert.get('message', '')}\n\n"
                    f"🕒 {format_time(alert.get('timestamp'))}"
                )


# =========================================
# RUN
# =========================================

dashboard()

st.divider()

st.caption(
    f"CampusPulse | Dernière actualisation : "
    f"{datetime.now().strftime('%H:%M:%S')}"
)