"""
BRUSH-MONITOR: DC Motor Condition Monitoring System
Sector-7 | ESP32 Motor Monitoring Unit

Professional SCADA Dashboard - Redesigned
Author: Research Project
"""

# ─────────────────────────────────────────────────────────────────────────────
# IMPORTS
# ─────────────────────────────────────────────────────────────────────────────
import streamlit as st
import paho.mqtt.client as mqtt
import json
import numpy as np
import joblib
import time
import queue
import pandas as pd
from datetime import datetime, timedelta
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots

# ─────────────────────────────────────────────────────────────────────────────
# PAGE CONFIGURATION  (must be first Streamlit call)
# ─────────────────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="BRUSH-MONITOR | DC Motor SCADA",
    page_icon="⚙️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─────────────────────────────────────────────────────────────────────────────
# COLOUR PALETTE & DESIGN TOKENS
# ─────────────────────────────────────────────────────────────────────────────
C = {
    "bg":          "#000000",
    "bg2":         "#0A0A0A",
    "panel":       "#101010",
    "border":      "#252525",
    "border_hi":   "#2C3480",
    "text":        "#FFFFFF",
    "text2":       "#A0A0A0",
    "accent":      "#2C3480",
    "accent_hi":   "#3D4DB0",
    "green":       "#22C55E",
    "amber":       "#F59E0B",
    "red":         "#EF4444",
    "chart_line":  "#3D6FFF",
    "chart_fill":  "rgba(61,111,255,0.08)",
}

# ─────────────────────────────────────────────────────────────────────────────
# THRESHOLDS
# ─────────────────────────────────────────────────────────────────────────────
THR = {
    "current_high":   0.55,   # A
    "current_low":    0.05,   # A
    "vib_high":       0.035,  # g
    "temp_high":      40.0,   # °C
    "temp_warn":      36.0,   # °C
    "volt_nom":       12.0,   # V
    "volt_tol":       0.5,    # ±V
    "health_optimal": 70.0,
    "health_degraded":40.0,
}

# ─────────────────────────────────────────────────────────────────────────────
# CUSTOM CSS (FIXED SIDEBAR ARROW)
# ─────────────────────────────────────────────────────────────────────────────
st.markdown(f"""
<style>
/* ── Fonts ──────────────────────────────────────────────────────────────── */
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=JetBrains+Mono:wght@400;500;600&display=swap');

/* ── Global Reset ───────────────────────────────────────────────────────── */
#MainMenu, footer {{visibility: hidden;}}
header {{background: transparent !important;}}
[data-testid="collapsedControl"] {{ display: block !important; visibility: visible !important; }}

html, body, [class*="css"] {{
    font-family: 'Inter', sans-serif;
    background-color: {C["bg"]};
    color: {C["text"]};
}}
.block-container {{
    padding: 0 2rem 2rem 2rem;
    max-width: 100%;
}}

/* ── Sidebar ────────────────────────────────────────────────────────────── */
[data-testid="stSidebar"] {{
    background-color: {C["bg2"]};
    border-right: 1px solid {C["border"]};
}}
[data-testid="stSidebar"] .stMarkdown {{
    color: {C["text"]};
}}

/* ── Header Banner ──────────────────────────────────────────────────────── */
.dash-header {{
    background: {C["bg2"]};
    border-bottom: 2px solid {C["accent"]};
    padding: 14px 28px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin: -1rem -2rem 1.5rem -2rem;
    position: sticky;
    top: 0;
    z-index: 999;
}}
.dash-header-brand {{
    display: flex;
    flex-direction: column;
}}
.dash-header-title {{
    font-family: 'JetBrains Mono', monospace;
    font-size: 20px;
    font-weight: 700;
    color: {C["text"]};
    letter-spacing: 3px;
}}
.dash-header-sub {{
    font-size: 10px;
    color: {C["text2"]};
    letter-spacing: 2px;
    text-transform: uppercase;
    margin-top: 2px;
}}
.dash-header-meta {{
    display: flex;
    gap: 28px;
    align-items: center;
}}
.meta-item {{
    display: flex;
    flex-direction: column;
    align-items: flex-end;
}}
.meta-label {{
    font-size: 9px;
    color: {C["text2"]};
    letter-spacing: 1.5px;
    text-transform: uppercase;
}}
.meta-value {{
    font-family: 'JetBrains Mono', monospace;
    font-size: 12px;
    color: {C["text"]};
    font-weight: 500;
}}
.status-dot-green {{
    display: inline-block;
    width: 8px; height: 8px;
    border-radius: 50%;
    background: {C["green"]};
    box-shadow: 0 0 6px {C["green"]};
    animation: pulse-green 2s infinite;
    margin-right: 5px;
    vertical-align: middle;
}}
.status-dot-red {{
    display: inline-block;
    width: 8px; height: 8px;
    border-radius: 50%;
    background: {C["red"]};
    box-shadow: 0 0 6px {C["red"]};
    margin-right: 5px;
    vertical-align: middle;
}}
.status-dot-amber {{
    display: inline-block;
    width: 8px; height: 8px;
    border-radius: 50%;
    background: {C["amber"]};
    box-shadow: 0 0 6px {C["amber"]};
    animation: pulse-amber 2s infinite;
    margin-right: 5px;
    vertical-align: middle;
}}
@keyframes pulse-green {{
    0%,100% {{ box-shadow: 0 0 4px {C["green"]}; }}
    50%      {{ box-shadow: 0 0 12px {C["green"]}, 0 0 20px rgba(34,197,94,0.3); }}
}}
@keyframes pulse-amber {{
    0%,100% {{ box-shadow: 0 0 4px {C["amber"]}; }}
    50%      {{ box-shadow: 0 0 12px {C["amber"]}, 0 0 20px rgba(245,158,11,0.3); }}
}}

/* Live badge */
.live-badge {{
    background: {C["accent"]};
    color: #fff;
    font-family: 'JetBrains Mono', monospace;
    font-size: 10px;
    font-weight: 600;
    letter-spacing: 2px;
    padding: 4px 10px;
    border-radius: 3px;
    text-transform: uppercase;
}}
.demo-badge {{
    background: #7C3AED;
    color: #fff;
    font-family: 'JetBrains Mono', monospace;
    font-size: 10px;
    font-weight: 600;
    letter-spacing: 2px;
    padding: 4px 10px;
    border-radius: 3px;
    text-transform: uppercase;
}}

/* ── Section Heading ────────────────────────────────────────────────────── */
.section-heading {{
    display: flex;
    align-items: center;
    gap: 10px;
    margin: 1.8rem 0 1rem 0;
    padding-bottom: 8px;
    border-bottom: 1px solid {C["border"]};
}}
.section-label {{
    font-family: 'JetBrains Mono', monospace;
    font-size: 11px;
    font-weight: 600;
    letter-spacing: 2.5px;
    color: {C["accent_hi"]};
    text-transform: uppercase;
}}
.section-line {{
    flex: 1;
    height: 1px;
    background: {C["border"]};
}}

/* ── Metric Cards ────────────────────────────────────────────────────────── */
.metric-card {{
    background: {C["panel"]};
    border: 1px solid {C["border"]};
    border-radius: 6px;
    padding: 18px 20px;
    position: relative;
    overflow: hidden;
    transition: border-color 0.3s ease;
}}
.metric-card:hover {{
    border-color: {C["accent"]};
}}
.metric-card::before {{
    content: '';
    position: absolute;
    top: 0; left: 0; right: 0;
    height: 2px;
    background: {C["accent"]};
}}
.metric-card.warn::before {{ background: {C["amber"]}; }}
.metric-card.crit::before {{ background: {C["red"]}; }}
.metric-card.ok::before   {{ background: {C["green"]}; }}

.mc-icon {{
    font-size: 18px;
    margin-bottom: 8px;
    display: block;
}}
.mc-label {{
    font-size: 9px;
    font-weight: 600;
    letter-spacing: 2px;
    color: {C["text2"]};
    text-transform: uppercase;
    margin-bottom: 4px;
}}
.mc-value {{
    font-family: 'JetBrains Mono', monospace;
    font-size: 30px;
    font-weight: 600;
    color: {C["text"]};
    line-height: 1;
}}
.mc-unit {{
    font-size: 13px;
    color: {C["text2"]};
    font-weight: 400;
    margin-left: 2px;
}}
.mc-status {{
    font-size: 9px;
    letter-spacing: 1.5px;
    text-transform: uppercase;
    margin-top: 6px;
    font-weight: 600;
}}
.mc-status.ok   {{ color: {C["green"]}; }}
.mc-status.warn {{ color: {C["amber"]}; }}
.mc-status.crit {{ color: {C["red"]}; }}

/* ── Health Gauge Label ─────────────────────────────────────────────────── */
.health-status-optimal  {{ color: {C["green"]}; }}
.health-status-degraded {{ color: {C["amber"]}; }}
.health-status-critical {{ color: {C["red"]}; }}

/* ── Analysis Panel ─────────────────────────────────────────────────────── */
.analysis-panel {{
    background: {C["panel"]};
    border: 1px solid {C["border"]};
    border-radius: 6px;
    padding: 20px 24px;
    margin-bottom: 12px;
}}
.analysis-title {{
    font-family: 'JetBrains Mono', monospace;
    font-size: 11px;
    font-weight: 600;
    letter-spacing: 2px;
    text-transform: uppercase;
    color: {C["accent_hi"]};
    margin-bottom: 10px;
}}
.analysis-body {{
    font-size: 13px;
    color: {C["text2"]};
    line-height: 1.7;
}}
.tag {{
    display: inline-block;
    padding: 2px 8px;
    border-radius: 3px;
    font-size: 9px;
    font-weight: 700;
    letter-spacing: 1.5px;
    text-transform: uppercase;
    margin-bottom: 8px;
}}
.tag.measured  {{ background: rgba(44,52,128,0.3);  color: {C["accent_hi"]}; border: 1px solid {C["accent"]}; }}
.tag.possible  {{ background: rgba(245,158,11,0.15); color: {C["amber"]};     border: 1px solid {C["amber"]}; }}
.tag.confirmed {{ background: rgba(239,68,68,0.15);  color: {C["red"]};       border: 1px solid {C["red"]}; }}
.tag.normal    {{ background: rgba(34,197,94,0.15);  color: {C["green"]};     border: 1px solid {C["green"]}; }}

/* ── Status Panel ────────────────────────────────────────────────────────── */
.status-row {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 10px 0;
    border-bottom: 1px solid {C["border"]};
}}
.status-row:last-child {{ border-bottom: none; }}
.status-item-label {{
    font-size: 12px;
    color: {C["text2"]};
}}
.status-item-val {{
    font-family: 'JetBrains Mono', monospace;
    font-size: 11px;
    font-weight: 600;
    letter-spacing: 1px;
}}
.status-online  {{ color: {C["green"]}; }}
.status-offline {{ color: {C["red"]}; }}
.status-warn    {{ color: {C["amber"]}; }}

/* ── Event Log Table ─────────────────────────────────────────────────────── */
.event-table {{
    width: 100%;
    border-collapse: collapse;
    font-size: 12px;
}}
.event-table th {{
    font-family: 'JetBrains Mono', monospace;
    font-size: 9px;
    letter-spacing: 1.5px;
    text-transform: uppercase;
    color: {C["text2"]};
    padding: 8px 10px;
    border-bottom: 1px solid {C["border"]};
    text-align: left;
    background: {C["bg2"]};
}}
.event-table td {{
    padding: 8px 10px;
    border-bottom: 1px solid {C["border"]};
    color: {C["text"]};
    vertical-align: middle;
}}
.event-table tr:hover td {{ background: rgba(255,255,255,0.02); }}
.sev-critical {{
    color: {C["red"]};
    font-weight: 700;
    font-family: 'JetBrains Mono', monospace;
    font-size: 10px;
}}
.sev-warning {{
    color: {C["amber"]};
    font-weight: 600;
    font-family: 'JetBrains Mono', monospace;
    font-size: 10px;
}}
.sev-info {{
    color: {C["accent_hi"]};
    font-weight: 500;
    font-family: 'JetBrains Mono', monospace;
    font-size: 10px;
}}
.sev-normal {{
    color: {C["green"]};
    font-weight: 500;
    font-family: 'JetBrains Mono', monospace;
    font-size: 10px;
}}

/* ── Awaiting Banner ─────────────────────────────────────────────────────── */
.awaiting-banner {{
    text-align: center;
    padding: 80px 40px;
    border: 1px dashed {C["border"]};
    border-radius: 8px;
    margin-top: 60px;
    background: {C["panel"]};
}}

/* ── Sidebar Nav ─────────────────────────────────────────────────────────── */
.nav-item {{
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 9px 12px;
    border-radius: 4px;
    cursor: pointer;
    font-size: 13px;
    color: {C["text2"]};
    margin-bottom: 3px;
    transition: background 0.2s;
}}
.nav-item.active {{
    background: rgba(44,52,128,0.35);
    color: {C["text"]};
    border-left: 2px solid {C["accent_hi"]};
}}
.nav-item:hover {{ background: rgba(255,255,255,0.05); color: {C["text"]}; }}

/* ── Data refresh counter ────────────────────────────────────────────────── */
.refresh-info {{
    font-size: 10px;
    color: {C["text2"]};
    font-family: 'JetBrains Mono', monospace;
    letter-spacing: 1px;
}}
</style>
""", unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────────────────────
# LOAD ML MODEL
# ─────────────────────────────────────────────────────────────────────────────
@st.cache_resource
def load_model():
    try:
        bundle = joblib.load('model.joblib')
        return bundle
    except Exception as e:
        return None

bundle = load_model()
model_loaded = bundle is not None

if model_loaded:
    model   = bundle["model"]
    feats   = bundle["features"]
    h_a     = bundle["healthy_anchor"]
    f_a     = bundle["fault_anchor"]
    def to_health(s):
        return float(np.clip(100.0 * (s - f_a) / (h_a - f_a), 0, 100))
else:
    model = feats = h_a = f_a = None
    def to_health(s):
        return 0.0

# ─────────────────────────────────────────────────────────────────────────────
# MQTT SETUP
# ─────────────────────────────────────────────────────────────────────────────
@st.cache_resource
def get_mqtt_resources():
    q = queue.Queue()
    status = {"connected": False, "last_attempt": None}

    def on_connect(client, userdata, flags, rc, properties=None):
        if rc == 0:
            status["connected"] = True
            client.subscribe("motor/features")
        else:
            status["connected"] = False

    def on_disconnect(client, userdata, rc, properties=None):
        status["connected"] = False

    def on_message(client, userdata, msg):
        try:
            payload = msg.payload.decode("utf-8", errors="replace")
            q.put(payload)
        except Exception:
            pass

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION1)
    client.on_connect    = on_connect
    client.on_disconnect = on_disconnect
    client.on_message    = on_message
    try:
        client.connect("127.0.0.1", 1883, 60)
        client.loop_start()
        status["last_attempt"] = datetime.now()
    except Exception:
        pass
    return q, client, status

mqtt_q, mqtt_client, mqtt_status = get_mqtt_resources()

# ─────────────────────────────────────────────────────────────────────────────
# SESSION STATE INITIALISATION
# ─────────────────────────────────────────────────────────────────────────────
def init_state():
    defaults = {
        "history":        [],
        "latest_data":    None,
        "event_log":      [],
        "last_rx_time":   None,
        "run_count":      0,
        "active_section": "dashboard",
        "demo_toggle":    False,
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v

init_state()
st.session_state.run_count += 1

# ─────────────────────────────────────────────────────────────────────────────
# SIDEBAR
# ─────────────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("""
    <div style='padding: 16px 0 8px 0;'>
        <div style='font-family:"JetBrains Mono",monospace; font-size:14px; font-weight:700;
                    color:#fff; letter-spacing:2px;'>BRUSH-MONITOR</div>
        <div style='font-size:9px; color:#A0A0A0; letter-spacing:1.5px; margin-top:2px;'>
            CONTROL & NAVIGATION
        </div>
    </div>
    """, unsafe_allow_html=True)
    st.markdown("<hr style='border-color:#252525; margin:8px 0 16px;'>", unsafe_allow_html=True)

    # --- System Controls ---
    st.markdown("""<div style='font-size:9px; font-weight:700; letter-spacing:2px;
                    color:#A0A0A0; text-transform:uppercase; margin-bottom:10px;'>
                    System Controls</div>""", unsafe_allow_html=True)

    demo_mode = st.toggle("⬡  DEMO MODE", key="demo_toggle",
                          help="Enable simulated sensor data for demonstration")

    history_window = st.slider("History Window", min_value=20, max_value=200,
                                value=60, step=10,
                                help="Number of readings to retain")

    refresh_interval = st.selectbox("Auto-Refresh (s)", [1, 2, 3, 5], index=1)

    st.markdown("<hr style='border-color:#252525; margin:14px 0;'>", unsafe_allow_html=True)

    # --- MQTT Status ---
    mqtt_connected = mqtt_client.is_connected()
    dot_class   = "status-dot-green" if mqtt_connected else "status-dot-red"
    mqtt_label  = "ONLINE" if mqtt_connected else "OFFLINE"
    mqtt_color  = C["green"] if mqtt_connected else C["red"]
    st.markdown(f"""
    <div style='font-size:9px; font-weight:700; letter-spacing:2px;
                color:#A0A0A0; text-transform:uppercase; margin-bottom:8px;'>
        Connectivity
    </div>
    <div style='display:flex; align-items:center; gap:8px; margin-bottom:6px;'>
        <span class='{dot_class}'></span>
        <span style='font-size:11px; color:{C["text2"]};'>MQTT Broker</span>
        <span style='font-family:"JetBrains Mono",monospace; font-size:10px;
                     color:{mqtt_color}; margin-left:auto;'>{mqtt_label}</span>
    </div>
    """, unsafe_allow_html=True)

    last_rx = st.session_state.last_rx_time
    if last_rx:
        age = (datetime.now() - last_rx).total_seconds()
        age_str = f"{int(age)}s ago"
        age_color = C["green"] if age < 10 else (C["amber"] if age < 30 else C["red"])
    else:
        age_str   = "No data"
        age_color = C["text2"]
    st.markdown(f"""
    <div style='font-size:11px; color:{C["text2"]}; display:flex;
                justify-content:space-between; margin-bottom:4px;'>
        <span>Last Packet</span>
        <span style='font-family:"JetBrains Mono",monospace; color:{age_color};'>{age_str}</span>
    </div>
    """, unsafe_allow_html=True)

    if demo_mode:
        st.markdown("""
        <div style='background:rgba(124,58,237,0.15); border:1px solid rgba(124,58,237,0.4);
                    border-radius:4px; padding:8px 10px; margin-top:10px; font-size:11px;
                    color:#C4B5FD; text-align:center; letter-spacing:1px;'>
            ⬡ DEMO DATA ACTIVE
        </div>""", unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────────────────────
# HELPER: GENERATE DEMO DATA
# ─────────────────────────────────────────────────────────────────────────────
_demo_phase = {"t": 0.0}

def generate_demo_data():
    t = _demo_phase["t"]
    _demo_phase["t"] += 0.12
    # Slow oscillation to make the demo visually dynamic
    health_base = 82 + 12 * np.sin(t * 0.25) - 4 * np.sin(t * 1.1)
    health_val  = float(np.clip(health_base + np.random.normal(0, 1.5), 0, 100))
    return {
        "current_mean": round(float(0.28 + 0.08 * np.sin(t * 0.5) + np.random.normal(0, 0.015)), 4),
        "vib_rms":      round(float(0.015 + 0.005 * np.sin(t * 1.3) + abs(np.random.normal(0, 0.003))), 5),
        "temp_c":       round(float(31.5 + 1.5 * np.sin(t * 0.1) + np.random.normal(0, 0.3)), 2),
        "volt":         round(float(12.0 + 0.15 * np.sin(t * 0.7) + np.random.normal(0, 0.03)), 3),
        "health":       round(health_val, 2),
    }

# ─────────────────────────────────────────────────────────────────────────────
# DATA INGESTION
# ─────────────────────────────────────────────────────────────────────────────
new_data = False
parse_error = False

if demo_mode:
    raw = generate_demo_data()
    st.session_state.latest_data = raw
    new_data = True
else:
    try:
        while not mqtt_q.empty():
            raw_str = mqtt_q.get_nowait()
            try:
                parsed = json.loads(raw_str)
                st.session_state.latest_data = parsed
                new_data = True
            except json.JSONDecodeError:
                parse_error = True
    except queue.Empty:
        pass

# Run model if health not already computed
if new_data and st.session_state.latest_data is not None:
    d = st.session_state.latest_data.copy()
    if "health" not in d and model_loaded and feats:
        try:
            x  = np.array([[float(d.get(k, 0.0)) for k in feats]])
            d["health"] = to_health(model.decision_function(x)[0])
        except Exception:
            d["health"] = 0.0
    d["time"]      = datetime.now()
    d["time_str"]  = d["time"].strftime("%H:%M:%S")
    st.session_state.history.append(d)
    if len(st.session_state.history) > history_window:
        st.session_state.history = st.session_state.history[-history_window:]
    st.session_state.last_rx_time = d["time"]
    new_data = True

# ─────────────────────────────────────────────────────────────────────────────
# EVENT LOG GENERATOR
# ─────────────────────────────────────────────────────────────────────────────
def maybe_log_event(d, prev_health):
    h  = d.get("health", 100)
    t  = d.get("temp_c", 0)
    v  = d.get("vib_rms", 0)
    c  = d.get("current_mean", 0)
    vl = d.get("volt", 12.0)
    ts = datetime.now().strftime("%H:%M:%S")
    log = st.session_state.event_log

    def add(event, param, sev):
        entry = {"Timestamp": ts, "Event": event, "Parameter": param,
                 "Severity": sev, "Status": "ACTIVE"}
        log.append(entry)
        if len(log) > 200:
            log.pop(0)

    if h < THR["health_degraded"]:
        add("Health index below CRITICAL threshold", f"Health={h:.1f}%", "CRITICAL")
    elif h < THR["health_optimal"]:
        add("Health index below OPTIMAL threshold", f"Health={h:.1f}%", "WARNING")

    if t >= THR["temp_high"]:
        add("High core temperature detected", f"Temp={t:.1f}°C", "CRITICAL")
    elif t >= THR["temp_warn"]:
        add("Temperature approaching limit", f"Temp={t:.1f}°C", "WARNING")

    if v >= THR["vib_high"]:
        add("Abnormal vibration level detected", f"Vib={v:.4f}g", "WARNING")

    if c >= THR["current_high"]:
        add("Current consumption elevated", f"Cur={c:.2f}A", "WARNING")
    elif c <= THR["current_low"] and c > 0:
        add("Unusually low current draw", f"Cur={c:.2f}A", "WARNING")

    volt_dev = abs(vl - THR["volt_nom"])
    if volt_dev > THR["volt_tol"]:
        add("Supply voltage out of nominal range", f"Volt={vl:.2f}V", "WARNING")

    if not mqtt_client.is_connected() and not demo_mode:
        add("MQTT broker connection lost", "MQTT", "CRITICAL")

# ─────────────────────────────────────────────────────────────────────────────
# COMPUTE DISPLAY VALUES
# ─────────────────────────────────────────────────────────────────────────────
df  = pd.DataFrame(st.session_state.history) if st.session_state.history else pd.DataFrame()
d   = st.session_state.latest_data or {}

# Rolling health (5-point average for stability)
if not df.empty and "health" in df.columns:
    h_s = float(df["health"].tail(5).mean())
else:
    h_s = d.get("health", 0.0)

# Health state
if   h_s >= THR["health_optimal"]:  state="OPTIMAL";   state_color=C["green"];  state_cls="ok"
elif h_s >= THR["health_degraded"]: state="DEGRADED";  state_color=C["amber"];  state_cls="warn"
else:                                state="CRITICAL";  state_color=C["red"];    state_cls="crit"

# Event logging (only when new data arrives)
if new_data and d:
    prev = float(df["health"].iloc[-2]) if (not df.empty and len(df) >= 2) else h_s
    maybe_log_event(d, prev)

# ─────────────────────────────────────────────────────────────────────────────
# PLOTLY CHART HELPERS
# ─────────────────────────────────────────────────────────────────────────────
CHART_LAYOUT = dict(
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor ="rgba(16,16,16,1)",
    font=dict(family="JetBrains Mono, monospace", color=C["text2"], size=10),
    margin=dict(l=46, r=16, t=28, b=36),
    xaxis=dict(
        gridcolor=C["border"], gridwidth=1, zeroline=False,
        linecolor=C["border"], tickfont=dict(size=9),
    ),
    yaxis=dict(
        gridcolor=C["border"], gridwidth=1, zeroline=False,
        linecolor=C["border"], tickfont=dict(size=9),
    ),
    legend=dict(bgcolor="rgba(0,0,0,0)", font=dict(size=9)),
    hovermode="x unified",
)

def sparkline_fig(x_vals, y_vals, color, unit="", height=140, title=""):
    """Create a compact Plotly sparkline with fill."""
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=x_vals, y=y_vals,
        mode="lines",
        line=dict(color=color, width=1.5, shape="spline", smoothing=0.6),
        fill="tozeroy",
        fillcolor=f"rgba({int(color[1:3],16)},{int(color[3:5],16)},{int(color[5:7],16)},0.08)",
        name=unit,
        hovertemplate=f"%{{y:.3f}}{unit}<extra></extra>",
    ))
    layout = CHART_LAYOUT.copy()
    layout.update(height=height, title=dict(text=title, font=dict(size=10, color=C["text2"])))
    layout["margin"] = dict(l=40, r=10, t=22, b=28)
    layout["xaxis"]["showticklabels"] = False
    fig.update_layout(**layout)
    return fig

def time_series_fig(df_in, col, label, unit, color, height=230):
    """Full time-series chart for the analytics section."""
    fig = go.Figure()
    if not df_in.empty and col in df_in.columns:
        x  = df_in["time_str"] if "time_str" in df_in.columns else list(range(len(df_in)))
        y  = df_in[col].astype(float)
        fig.add_trace(go.Scatter(
            x=x, y=y,
            mode="lines",
            line=dict(color=color, width=2, shape="spline", smoothing=0.5),
            fill="tozeroy",
            fillcolor=f"rgba({int(color[1:3],16)},{int(color[3:5],16)},{int(color[5:7],16)},0.07)",
            name=label,
            hovertemplate=f"<b>%{{x}}</b><br>{label}: %{{y:.4f}} {unit}<extra></extra>",
        ))
        # Threshold lines
        thr_map = {
            "temp_c":       (THR["temp_warn"], THR["temp_high"]),
            "current_mean": (None,             THR["current_high"]),
            "vib_rms":      (None,             THR["vib_high"]),
        }
        if col in thr_map:
            w, c_thr = thr_map[col]
            if w:
                fig.add_hline(y=w, line_dash="dot",  line_color=C["amber"], line_width=1,
                              annotation_text=f"WARN {w}{unit}", annotation_font_size=8,
                              annotation_font_color=C["amber"])
            if c_thr:
                fig.add_hline(y=c_thr, line_dash="dot", line_color=C["red"], line_width=1,
                              annotation_text=f"CRIT {c_thr}{unit}", annotation_font_size=8,
                              annotation_font_color=C["red"])

    layout = CHART_LAYOUT.copy()
    layout.update(
        height=height,
        yaxis=dict(**CHART_LAYOUT["yaxis"], title=dict(text=unit, font=dict(size=10))),
        xaxis=dict(**CHART_LAYOUT["xaxis"], title=dict(text="Time", font=dict(size=10)),
                   tickangle=-30),
    )
    fig.update_layout(**layout)
    return fig

def health_gauge_fig(health_val, state_col):
    """Plotly semicircular gauge for motor health."""
    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=health_val,
        number=dict(
            suffix="%",
            font=dict(size=42, color=C["text"], family="JetBrains Mono, monospace"),
        ),
        gauge=dict(
            axis=dict(
                range=[0, 100],
                tickwidth=1,
                tickcolor=C["border"],
                tickvals=[0, 25, 50, 75, 100],
                ticktext=["0", "25", "50", "75", "100"],
                tickfont=dict(size=9, color=C["text2"]),
            ),
            bar=dict(color=state_col, thickness=0.25),
            bgcolor=C["panel"],
            borderwidth=1,
            bordercolor=C["border"],
            steps=[
                dict(range=[0,  40], color="rgba(239,68,68,0.10)"),
                dict(range=[40, 70], color="rgba(245,158,11,0.10)"),
                dict(range=[70,100], color="rgba(34,197,94,0.10)"),
            ],
            threshold=dict(
                line=dict(color=state_col, width=2),
                thickness=0.7,
                value=health_val,
            ),
        ),
    ))
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor ="rgba(0,0,0,0)",
        margin=dict(l=20, r=20, t=30, b=10),
        height=260,
        font=dict(color=C["text"], family="JetBrains Mono, monospace"),
    )
    return fig

# ─────────────────────────────────────────────────────────────────────────────
# HEADER
# ─────────────────────────────────────────────────────────────────────────────
now_str  = datetime.now().strftime("%Y-%m-%d  %H:%M:%S")
mqtt_con = mqtt_client.is_connected()
mode_badge = (
    "<span class='demo-badge'>⬡ DEMO</span>"
    if demo_mode else
    "<span class='live-badge'>● LIVE</span>"
)
mqtt_badge = (
    f"<span class='status-dot-green'></span><span style='font-family:JetBrains Mono,monospace;"
    f"font-size:10px;color:{C['green']};font-weight:600;'>CONNECTED</span>"
    if mqtt_con else
    f"<span class='status-dot-red'></span><span style='font-family:JetBrains Mono,monospace;"
    f"font-size:10px;color:{C['red']};font-weight:600;'>OFFLINE</span>"
)

st.markdown(f"""
<div class='dash-header'>
    <div class='dash-header-brand'>
        <div class='dash-header-title'>⚙ BRUSH-MONITOR</div>
        <div class='dash-header-sub'>DC Motor Condition Monitoring System</div>
    </div>
    <div class='dash-header-meta'>
        <div class='meta-item'>
            <span class='meta-label'>System ID</span>
            <span class='meta-value'>SECTOR-7</span>
        </div>
        <div class='meta-item'>
            <span class='meta-label'>Device</span>
            <span class='meta-value'>ESP32-MMU</span>
        </div>
        <div class='meta-item'>
            <span class='meta-label'>MQTT</span>
            <span class='meta-value'>{mqtt_badge}</span>
        </div>
        <div class='meta-item'>
            <span class='meta-label'>Mode</span>
            <span class='meta-value'>{mode_badge}</span>
        </div>
        <div class='meta-item'>
            <span class='meta-label'>Timestamp</span>
            <span class='meta-value' style='font-size:11px;'>{now_str}</span>
        </div>
    </div>
</div>
""", unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────────────────────
# MODEL WARNING
# ─────────────────────────────────────────────────────────────────────────────
if not model_loaded:
    st.warning("⚠️  **model.joblib not found.** Place the trained model file in the same directory "
               "and restart. Health index will display as 0 until the model is loaded.")

if parse_error:
    st.warning("⚠️  One or more MQTT packets contained malformed JSON and were discarded.")

# ─────────────────────────────────────────────────────────────────────────────
# STALE DATA WARNING
# ─────────────────────────────────────────────────────────────────────────────
if not demo_mode and st.session_state.last_rx_time:
    stale_age = (datetime.now() - st.session_state.last_rx_time).total_seconds()
    if stale_age > 30:
        st.error(f"⚠️  **STALE DATA — Last telemetry received {int(stale_age)}s ago.** "
                 "Readings shown may not reflect the current motor state.")

# ─────────────────────────────────────────────────────────────────────────────
# NO-DATA WAITING SCREEN (WITH FIXED BUTTON)
# ─────────────────────────────────────────────────────────────────────────────
if st.session_state.latest_data is None:
    st.markdown(f"""
    <div class='awaiting-banner'>
        <div style='font-size:36px; margin-bottom:16px;'>⚙</div>
        <div style='font-family:"JetBrains Mono",monospace; font-size:18px; font-weight:700;
                    color:{C["text"]}; letter-spacing:3px; margin-bottom:10px;'>
            AWAITING TELEMETRY
        </div>
        <div style='color:{C["text2"]}; font-size:13px; max-width:400px; margin:0 auto 20px;'>
            No data received yet. Start your ESP32 device or enable <strong>DEMO MODE</strong>
            in the sidebar to begin monitoring.
        </div>
        <div style='font-family:"JetBrains Mono",monospace; font-size:10px; color:{C["accent_hi"]};
                    letter-spacing:2px;'>
            Listening on MQTT &nbsp;·&nbsp; 127.0.0.1:1883 &nbsp;·&nbsp; motor/features
        </div>
    </div>
    """, unsafe_allow_html=True)
    
    # START DEMO BUTTON
    _, col_btn, _ = st.columns([1, 2, 1])
    with col_btn:
        if st.button("🚀 START DEMO MODE (No Hardware)", use_container_width=True):
            st.session_state.demo_toggle = True
            st.rerun()
            
    time.sleep(refresh_interval)
    st.rerun()
    st.stop()

# ─────────────────────────────────────────────────────────────────────────────
# SECTION HEADING HELPER
# ─────────────────────────────────────────────────────────────────────────────
def section_heading(label):
    st.markdown(f"""
    <div class='section-heading'>
        <span class='section-label'>{label}</span>
        <span class='section-line'></span>
    </div>""", unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────────────────────
# METRIC CARD HELPER
# ─────────────────────────────────────────────────────────────────────────────
def metric_card(icon, label, value_str, unit, status_label, card_cls=""):
    status_cls = {"NORMAL": "ok", "WARNING": "warn", "CRITICAL": "crit"}.get(status_label, "ok")
    return f"""
    <div class='metric-card {card_cls}'>
        <span class='mc-icon'>{icon}</span>
        <div class='mc-label'>{label}</div>
        <div class='mc-value'>{value_str}<span class='mc-unit'>{unit}</span></div>
        <div class='mc-status {status_cls}'>▸ {status_label}</div>
    </div>"""

# ─────────────────────────────────────────────────────────────────────────────
# PULL VALUES
# ─────────────────────────────────────────────────────────────────────────────
cur  = d.get("current_mean", 0.0)
vib  = d.get("vib_rms",      0.0)
tmp  = d.get("temp_c",       0.0)
vlt  = d.get("volt",         0.0)

# Per-sensor status
def cur_status():
    if cur >= THR["current_high"]: return "CRITICAL", "crit"
    if cur <= THR["current_low"] and cur > 0: return "WARNING", "warn"
    return "NORMAL", "ok"

def vib_status():
    if vib >= THR["vib_high"]: return "WARNING", "warn"
    return "NORMAL", "ok"

def tmp_status():
    if tmp >= THR["temp_high"]: return "CRITICAL", "crit"
    if tmp >= THR["temp_warn"]: return "WARNING",  "warn"
    return "NORMAL", "ok"

def vlt_status():
    if abs(vlt - THR["volt_nom"]) > THR["volt_tol"]: return "WARNING", "warn"
    return "NORMAL", "ok"

# ─────────────────────────────────────────────────────────────────────────────
# ════════════════════════════════════════════════════════════════════
# SECTION A: MOTOR HEALTH
# ════════════════════════════════════════════════════════════════════
# ─────────────────────────────────────────────────────────────────────────────
section_heading("A  ▸  Motor Health Overview")

col_gauge, col_health_meta = st.columns([1, 1.4], gap="large")

with col_gauge:
    fig_gauge = health_gauge_fig(h_s, state_color)
    st.plotly_chart(fig_gauge, use_container_width=True, config={"displayModeBar": False})

    # Trend badge
    if len(df) >= 6 and "health" in df.columns:
        trend_delta = float(df["health"].iloc[-1]) - float(df["health"].iloc[-6])
        trend_icon  = "▲" if trend_delta > 1 else ("▼" if trend_delta < -1 else "◆")
        trend_color = C["green"] if trend_delta > 1 else (C["red"] if trend_delta < -1 else C["text2"])
        trend_label = "IMPROVING" if trend_delta > 1 else ("DECLINING" if trend_delta < -1 else "STABLE")
    else:
        trend_icon  = "◆"
        trend_color = C["text2"]
        trend_label = "STABLE"

    st.markdown(f"""
    <div style='display:flex; justify-content:center; gap:24px; margin-top:-8px;'>
        <div style='text-align:center;'>
            <div style='font-size:9px; color:{C["text2"]}; letter-spacing:1.5px;'>STATUS</div>
            <div style='font-family:"JetBrains Mono",monospace; font-size:15px;
                        font-weight:700; color:{state_color};'>{state}</div>
        </div>
        <div style='text-align:center;'>
            <div style='font-size:9px; color:{C["text2"]}; letter-spacing:1.5px;'>TREND</div>
            <div style='font-family:"JetBrains Mono",monospace; font-size:15px;
                        font-weight:700; color:{trend_color};'>{trend_icon} {trend_label}</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

with col_health_meta:
    # FIXED: Removed HTML comments and indentation inside the f-string so it renders properly
    st.markdown(f"""
<div style='padding-top:8px;'>
    <div style='background:{C["panel"]}; border:1px solid {C["border"]}; border-radius:6px; padding:16px 20px; margin-bottom:14px;'>
        <div style='font-size:9px; font-weight:700; letter-spacing:2px; color:{C["text2"]}; text-transform:uppercase; margin-bottom:12px;'>
            Classification Reference
        </div>
        <div style='display:flex; flex-direction:column; gap:8px;'>
            <div style='display:flex; align-items:center; gap:12px;'>
                <div style='width:8px; height:8px; border-radius:50%; background:{C["green"]};'></div>
                <span style='font-family:"JetBrains Mono",monospace; font-size:11px; color:{C["green"]}; width:80px;'>70 – 100%</span>
                <span style='font-size:12px; color:{C["text2"]};'>OPTIMAL — Motor operating within normal parameters</span>
            </div>
            <div style='display:flex; align-items:center; gap:12px;'>
                <div style='width:8px; height:8px; border-radius:50%; background:{C["amber"]};'></div>
                <span style='font-family:"JetBrains Mono",monospace; font-size:11px; color:{C["amber"]}; width:80px;'>40 – 69%</span>
                <span style='font-size:12px; color:{C["text2"]};'>DEGRADED — Performance deviation detected</span>
            </div>
            <div style='display:flex; align-items:center; gap:12px;'>
                <div style='width:8px; height:8px; border-radius:50%; background:{C["red"]};'></div>
                <span style='font-family:"JetBrains Mono",monospace; font-size:11px; color:{C["red"]}; width:80px;'>0 – 39%</span>
                <span style='font-size:12px; color:{C["text2"]};'>CRITICAL — Immediate inspection recommended</span>
            </div>
        </div>
    </div>
    <div style='background:{C["panel"]}; border:1px solid {C["border"]}; border-radius:6px; padding:16px 20px;'>
        <div style='font-size:9px; font-weight:700; letter-spacing:2px; color:{C["text2"]}; text-transform:uppercase; margin-bottom:12px;'>
            Current Reading
        </div>
        <div style='display:flex; gap:28px; flex-wrap:wrap;'>
            <div>
                <div style='font-size:9px; color:{C["text2"]}; letter-spacing:1px;'>INSTANT</div>
                <div style='font-family:"JetBrains Mono",monospace; font-size:22px; font-weight:700; color:{state_color};'>{d.get("health", 0):.1f}%</div>
            </div>
            <div>
                <div style='font-size:9px; color:{C["text2"]}; letter-spacing:1px;'>5-PT AVG</div>
                <div style='font-family:"JetBrains Mono",monospace; font-size:22px; font-weight:700; color:{state_color};'>{h_s:.1f}%</div>
            </div>
            <div>
                <div style='font-size:9px; color:{C["text2"]}; letter-spacing:1px;'>READINGS</div>
                <div style='font-family:"JetBrains Mono",monospace; font-size:22px; font-weight:700; color:{C["text"]};'>{len(df)}</div>
            </div>
        </div>
    </div>
</div>
""", unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────────────────────
# SECTION B: SENSOR METRIC CARDS
# ─────────────────────────────────────────────────────────────────────────────
section_heading("B  ▸  Real-Time Sensor Readings")

c1, c2, c3, c4 = st.columns(4, gap="medium")

cur_stat, cur_cls = cur_status()
vib_stat, vib_cls = vib_status()
tmp_stat, tmp_cls = tmp_status()
vlt_stat, vlt_cls = vlt_status()

with c1:
    st.markdown(metric_card("⚡", "Current Draw",
                             f"{cur:.3f}", " A", cur_stat, cur_cls), unsafe_allow_html=True)
    if not df.empty and "current_mean" in df.columns and len(df) > 2:
        fig_s = sparkline_fig(df["time_str"], df["current_mean"].astype(float), C["chart_line"], "A")
        st.plotly_chart(fig_s, use_container_width=True, config={"displayModeBar": False})

with c2:
    st.markdown(metric_card("〰", "Vibration RMS",
                             f"{vib:.4f}", " g", vib_stat, vib_cls), unsafe_allow_html=True)
    if not df.empty and "vib_rms" in df.columns and len(df) > 2:
        vib_color = C["red"] if vib_stat == "WARNING" else C["chart_line"]
        fig_s = sparkline_fig(df["time_str"], df["vib_rms"].astype(float), vib_color, "g")
        st.plotly_chart(fig_s, use_container_width=True, config={"displayModeBar": False})

with c3:
    st.markdown(metric_card("🌡", "Core Temperature",
                             f"{tmp:.1f}", " °C", tmp_stat, tmp_cls), unsafe_allow_html=True)
    if not df.empty and "temp_c" in df.columns and len(df) > 2:
        tmp_color = C["red"] if tmp_stat == "CRITICAL" else (C["amber"] if tmp_stat == "WARNING" else C["chart_line"])
        fig_s = sparkline_fig(df["time_str"], df["temp_c"].astype(float), tmp_color, "°C")
        st.plotly_chart(fig_s, use_container_width=True, config={"displayModeBar": False})

with c4:
    st.markdown(metric_card("⊡", "Supply Voltage",
                             f"{vlt:.2f}", " V", vlt_stat, vlt_cls), unsafe_allow_html=True)
    if not df.empty and "volt" in df.columns and len(df) > 2:
        vlt_color = C["amber"] if vlt_stat == "WARNING" else C["green"]
        fig_s = sparkline_fig(df["time_str"], df["volt"].astype(float), vlt_color, "V")
        st.plotly_chart(fig_s, use_container_width=True, config={"displayModeBar": False})

# ─────────────────────────────────────────────────────────────────────────────
# SECTION C: LIVE TELEMETRY GRAPHS
# ─────────────────────────────────────────────────────────────────────────────
section_heading("C  ▸  Live Telemetry — Analytics")

if len(df) < 3:
    st.markdown(f"""
    <div style='background:{C["panel"]}; border:1px dashed {C["border"]}; border-radius:6px;
                padding:30px; text-align:center; color:{C["text2"]}; font-size:13px;'>
        Collecting telemetry — charts will appear once sufficient data is received.
    </div>
    """, unsafe_allow_html=True)
else:
    # Health + Current — row 1
    r1c1, r1c2 = st.columns(2, gap="medium")
    with r1c1:
        fig_h = time_series_fig(df, "health", "Motor Health Index", "%", C["green"], height=230)
        st.plotly_chart(fig_h, use_container_width=True, config={"displayModeBar": False})
    with r1c2:
        fig_c = time_series_fig(df, "current_mean", "Current Draw", "A", C["chart_line"], height=230)
        st.plotly_chart(fig_c, use_container_width=True, config={"displayModeBar": False})

    # Vibration + Temp + Voltage — row 2
    r2c1, r2c2, r2c3 = st.columns(3, gap="medium")
    with r2c1:
        fig_v = time_series_fig(df, "vib_rms", "Vibration RMS", "g",
                                 C["amber"] if vib_stat == "WARNING" else C["chart_line"], height=210)
        st.plotly_chart(fig_v, use_container_width=True, config={"displayModeBar": False})
    with r2c2:
        fig_t = time_series_fig(df, "temp_c", "Core Temperature", "°C",
                                 C["red"] if tmp_stat == "CRITICAL" else C["amber"] if tmp_stat == "WARNING" else "#94A3B8",
                                 height=210)
        st.plotly_chart(fig_t, use_container_width=True, config={"displayModeBar": False})
    with r2c3:
        fig_vl = time_series_fig(df, "volt", "Supply Voltage", "V",
                                  C["amber"] if vlt_stat == "WARNING" else C["green"], height=210)
        st.plotly_chart(fig_vl, use_container_width=True, config={"displayModeBar": False})

# ─────────────────────────────────────────────────────────────────────────────
# SECTION D: MOTOR CONDITION ANALYSIS
# ─────────────────────────────────────────────────────────────────────────────
section_heading("D  ▸  Intelligent Motor Condition Analysis")

def analysis_block(title, tag_label, tag_cls, body_html):
    st.markdown(f"""
    <div class='analysis-panel'>
        <div class='analysis-title'>{title}</div>
        <span class='tag {tag_cls}'>{tag_label}</span>
        <div class='analysis-body'>{body_html}</div>
    </div>
    """, unsafe_allow_html=True)

da1, da2 = st.columns(2, gap="medium")

with da1:
    # --- Overall Condition ---
    if state == "OPTIMAL":
        cond_tag   = "NORMAL"
        cond_cls   = "normal"
        cond_body  = (f"Motor health index is <b style='color:{C['green']};'>{h_s:.1f}%</b>, within "
                      f"the optimal operating range (70–100%). The ML model output indicates that the "
                      f"motor's electrical and mechanical signature is consistent with healthy baseline data.")
    elif state == "DEGRADED":
        cond_tag   = "MEASURED ABNORMALITY"
        cond_cls   = "possible"
        cond_body  = (f"Motor health index is <b style='color:{C['amber']};'>{h_s:.1f}%</b>, below "
                      f"the optimal threshold (70%). The model has detected a deviation from the "
                      f"healthy baseline. This does not confirm a specific fault but warrants "
                      f"closer monitoring and scheduled inspection.")
    else:
        cond_tag   = "CONFIRMED ABNORMALITY"
        cond_cls   = "confirmed"
        cond_body  = (f"Motor health index is <b style='color:{C['red']};'>{h_s:.1f}%</b>, below "
                      f"the CRITICAL threshold (40%). The ML model output is significantly outside "
                      f"the healthy operating region. <b>Immediate inspection is recommended.</b>")

    analysis_block("Overall Motor Condition", cond_tag, cond_cls, cond_body)

    # --- Current Analysis ---
    if cur_stat == "CRITICAL":
        c_tag, c_cls = "MEASURED ABNORMALITY", "possible"
        c_body = (f"Current draw of <b>{cur:.3f} A</b> exceeds the high-current threshold "
                  f"({THR['current_high']} A). Elevated current may indicate increased mechanical "
                  f"load, partial winding short, or brush contact deterioration. "
                  f"<i>Note: This is a measured deviation; the root cause requires physical inspection to confirm.</i>")
    elif cur_stat == "WARNING":
        c_tag, c_cls = "POSSIBLE INDICATION", "possible"
        c_body = (f"Current draw of <b>{cur:.3f} A</b> is unusually low. "
                  f"This may indicate intermittent contact or a partial disconnection. "
                  f"<i>Monitor for recurring pattern before concluding.</i>")
    else:
        c_tag, c_cls = "NORMAL", "normal"
        c_body = (f"Current draw of <b>{cur:.3f} A</b> is within the expected range. "
                  f"No abnormality detected in current consumption.")
    analysis_block("Current Consumption Analysis", c_tag, c_cls, c_body)

    # --- Voltage Analysis ---
    volt_dev = abs(vlt - THR["volt_nom"])
    if vlt_stat == "WARNING":
        v_tag, v_cls = "MEASURED DEVIATION", "possible"
        v_body = (f"Supply voltage of <b>{vlt:.3f} V</b> deviates by <b>{volt_dev:.2f} V</b> "
                  f"from the nominal {THR['volt_nom']} V (tolerance ±{THR['volt_tol']} V). "
                  f"Voltage instability can affect motor torque and current waveform. "
                  f"Check the power supply and connection integrity.")
    else:
        v_tag, v_cls = "NORMAL", "normal"
        v_body = (f"Supply voltage of <b>{vlt:.3f} V</b> is within the acceptable range "
                  f"(±{THR['volt_tol']} V of nominal {THR['volt_nom']} V). "
                  f"Power supply appears stable.")
    analysis_block("Voltage Stability Analysis", v_tag, v_cls, v_body)

with da2:
    # --- Vibration Analysis ---
    if vib_stat == "WARNING":
        vi_tag, vi_cls = "MEASURED ABNORMALITY", "possible"
        vi_body = (f"Vibration RMS of <b>{vib:.4f} g</b> exceeds the threshold "
                   f"({THR['vib_high']} g). Elevated vibration can indicate mechanical "
                   f"imbalance, bearing wear, or loose brush gear. "
                   f"<i>This is a measured deviation. Physical inspection is required "
                   f"to identify the mechanical source.</i>")
    else:
        vi_tag, vi_cls = "NORMAL", "normal"
        vi_body = (f"Vibration RMS of <b>{vib:.4f} g</b> is within the acceptable range "
                   f"(below {THR['vib_high']} g). No abnormal mechanical vibration detected.")
    analysis_block("Vibration Analysis", vi_tag, vi_cls, vi_body)

    # --- Temperature Analysis ---
    if tmp_stat == "CRITICAL":
        t_tag, t_cls = "CRITICAL — HIGH TEMPERATURE", "confirmed"
        t_body = (f"Core temperature of <b>{tmp:.1f} °C</b> exceeds the critical limit "
                  f"({THR['temp_high']} °C). High motor temperature can degrade insulation, "
                  f"accelerate brush wear, and reduce motor lifespan. "
                  f"<b>Reduce load or stop the motor and allow cooling.</b>")
    elif tmp_stat == "WARNING":
        t_tag, t_cls = "ELEVATED TEMPERATURE", "possible"
        t_body = (f"Core temperature of <b>{tmp:.1f} °C</b> has reached the warning level "
                  f"({THR['temp_warn']} °C). Monitor closely. Ensure adequate ventilation "
                  f"and verify that the motor is not running under excessive load.")
    else:
        t_tag, t_cls = "NORMAL", "normal"
        t_body = (f"Core temperature of <b>{tmp:.1f} °C</b> is within the normal operating "
                  f"range. Thermal conditions are satisfactory.")
    analysis_block("Temperature Analysis", t_tag, t_cls, t_body)

    # --- Maintenance Recommendation ---
    if state == "CRITICAL" or tmp_stat == "CRITICAL":
        rec_tag, rec_cls = "IMMEDIATE ACTION", "confirmed"
        rec_body = ("Stop motor operation and perform a full physical inspection. "
                    "Check brushes, commutator surface, bearing condition, and wiring. "
                    "Do not resume operation until the fault has been identified and corrected.")
    elif state == "DEGRADED" or vib_stat == "WARNING" or cur_stat in ("WARNING", "CRITICAL"):
        rec_tag, rec_cls = "SCHEDULED INSPECTION", "possible"
        rec_body = ("Schedule a maintenance inspection within the next operating cycle. "
                    "Inspect motor brushes for wear, check commutator for scoring or contamination, "
                    "and verify brush spring tension. Continue monitoring sensor trends.")
    else:
        rec_tag, rec_cls = "ROUTINE MONITORING", "normal"
        rec_body = ("All parameters are within normal limits. Continue routine monitoring. "
                    "No immediate maintenance action required. Adhere to scheduled "
                    "preventive maintenance intervals.")
    analysis_block("Maintenance Recommendation", rec_tag, rec_cls, rec_body)

# ─────────────────────────────────────────────────────────────────────────────
# SECTION E: SYSTEM STATUS
# ─────────────────────────────────────────────────────────────────────────────
section_heading("E  ▸  System Status & Connectivity")

def status_indicator(label, status_str, status_cls):
    return f"""
    <div class='status-row'>
        <span class='status-item-label'>{label}</span>
        <span class='status-item-val status-{status_cls}'>{status_str}</span>
    </div>"""

es1, es2 = st.columns(2, gap="medium")

with es1:
    mqtt_s   = "online" if mqtt_client.is_connected() else "offline"
    mqtt_str = "ONLINE" if mqtt_client.is_connected() else "OFFLINE"

    if st.session_state.last_rx_time:
        age_s = (datetime.now() - st.session_state.last_rx_time).total_seconds()
        telem_str = "RECEIVING" if age_s < 10 else ("STALE" if age_s < 60 else "NO DATA")
        telem_cls = "online"    if age_s < 10 else ("warn"  if age_s < 60 else "offline")
    else:
        telem_str = "NO DATA"
        telem_cls = "offline"

    esp_s   = "online" if (mqtt_client.is_connected() and telem_str == "RECEIVING") else "warn" if telem_str == "STALE" else "offline"
    esp_str = "CONNECTED" if esp_s == "online" else ("STALE LINK" if esp_s == "warn" else "NOT DETECTED")

    model_s   = "online" if model_loaded else "offline"
    model_str = "LOADED" if model_loaded else "NOT FOUND"

    st.markdown(f"""
    <div style='background:{C["panel"]}; border:1px solid {C["border"]}; border-radius:6px;
                padding:16px 20px;'>
        <div style='font-size:9px; font-weight:700; letter-spacing:2px; color:{C["text2"]};
                    text-transform:uppercase; margin-bottom:4px;'>Component Status</div>
        {status_indicator("ESP32 Motor Monitoring Unit", esp_str, esp_s)}
        {status_indicator("MQTT Broker (127.0.0.1:1883)", mqtt_str, mqtt_s)}
        {status_indicator("Incoming Telemetry", telem_str, telem_cls)}
        {status_indicator("ML Model (model.joblib)", model_str, model_s)}
        {status_indicator("Monitoring System", "ACTIVE" if True else "STOPPED", "online")}
    </div>
    """, unsafe_allow_html=True)

with es2:
    last_ts = st.session_state.last_rx_time.strftime("%Y-%m-%d  %H:%M:%S") if st.session_state.last_rx_time else "—"
    mode_str = "DEMO (Simulated)" if demo_mode else "LIVE (MQTT)"
    readings = len(df)
    mqtt_topic = "motor/features"

    st.markdown(f"""
    <div style='background:{C["panel"]}; border:1px solid {C["border"]}; border-radius:6px;
                padding:16px 20px;'>
        <div style='font-size:9px; font-weight:700; letter-spacing:2px; color:{C["text2"]};
                    text-transform:uppercase; margin-bottom:4px;'>Session Information</div>
        <div class='status-row'>
            <span class='status-item-label'>Last Telemetry Received</span>
            <span style='font-family:"JetBrains Mono",monospace; font-size:10px;
                         color:{C["text"]};'>{last_ts}</span>
        </div>
        <div class='status-row'>
            <span class='status-item-label'>Operating Mode</span>
            <span style='font-family:"JetBrains Mono",monospace; font-size:10px;
                         color:{C["accent_hi"]};'>{mode_str}</span>
        </div>
        <div class='status-row'>
            <span class='status-item-label'>MQTT Topic</span>
            <span style='font-family:"JetBrains Mono",monospace; font-size:10px;
                         color:{C["text"]};'>{mqtt_topic}</span>
        </div>
        <div class='status-row'>
            <span class='status-item-label'>Total Readings Collected</span>
            <span style='font-family:"JetBrains Mono",monospace; font-size:10px;
                         color:{C["text"]};'>{readings}</span>
        </div>
        <div class='status-row'>
            <span class='status-item-label'>History Window</span>
            <span style='font-family:"JetBrains Mono",monospace; font-size:10px;
                         color:{C["text"]};'>{history_window} readings</span>
        </div>
        <div class='status-row'>
            <span class='status-item-label'>Auto-Refresh Interval</span>
            <span style='font-family:"JetBrains Mono",monospace; font-size:10px;
                         color:{C["text"]};'>{refresh_interval}s</span>
        </div>
    </div>
    """, unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────────────────────
# SECTION F: EVENT LOG
# ─────────────────────────────────────────────────────────────────────────────
section_heading("F  ▸  Maintenance & Event Log")

log = st.session_state.event_log

if not log:
    st.markdown(f"""
    <div style='background:{C["panel"]}; border:1px solid {C["border"]}; border-radius:6px;
                padding:20px; text-align:center; color:{C["text2"]}; font-size:12px;'>
        No events recorded yet. Events are generated automatically when sensor thresholds are exceeded.
    </div>
    """, unsafe_allow_html=True)
else:
    # Show last 30 events, most recent first
    recent = list(reversed(log[-30:]))
    sev_cls_map = {
        "CRITICAL": "sev-critical",
        "WARNING":  "sev-warning",
        "INFO":     "sev-info",
        "NORMAL":   "sev-normal",
    }
    rows_html = ""
    for entry in recent:
        sc = sev_cls_map.get(entry["Severity"], "sev-info")
        rows_html += f"""
        <tr>
            <td style='font-family:"JetBrains Mono",monospace; font-size:11px;
                       color:{C["text2"]};'>{entry["Timestamp"]}</td>
            <td>{entry["Event"]}</td>
            <td style='font-family:"JetBrains Mono",monospace; font-size:10px;
                       color:{C["text2"]};'>{entry["Parameter"]}</td>
            <td><span class='{sc}'>{entry["Severity"]}</span></td>
            <td><span style='font-size:10px; color:{C["text2"]};'>{entry["Status"]}</span></td>
        </tr>"""

    st.markdown(f"""
    <div style='background:{C["panel"]}; border:1px solid {C["border"]}; border-radius:6px;
                padding:16px 20px; overflow-x:auto;'>
        <table class='event-table'>
            <thead>
                <tr>
                    <th>Timestamp</th>
                    <th>Event</th>
                    <th>Parameter</th>
                    <th>Severity</th>
                    <th>Status</th>
                </tr>
            </thead>
            <tbody>{rows_html}</tbody>
        </table>
    </div>
    """, unsafe_allow_html=True)

    col_clr, _ = st.columns([1, 5])
    with col_clr:
        if st.button("🗑 Clear Event Log", use_container_width=True):
            st.session_state.event_log = []
            st.rerun()

# ─────────────────────────────────────────────────────────────────────────────
# FOOTER
# ─────────────────────────────────────────────────────────────────────────────
st.markdown(f"""
<div style='margin-top:40px; padding:14px 0; border-top:1px solid {C["border"]};
            display:flex; justify-content:space-between; align-items:center;'>
    <span style='font-size:10px; color:{C["text2"]};'>
        BRUSH-MONITOR &nbsp;|&nbsp; DC Motor Condition Monitoring System &nbsp;|&nbsp; SECTOR-7
    </span>
    <span style='font-size:10px; font-family:"JetBrains Mono",monospace; color:{C["text2"]};'>
        ESP32-MMU &nbsp;·&nbsp; MQTT 127.0.0.1:1883 &nbsp;·&nbsp; motor/features
    </span>
</div>
""", unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────────────────────
# AUTO-REFRESH
# ─────────────────────────────────────────────────────────────────────────────
time.sleep(refresh_interval)
st.rerun()