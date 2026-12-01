# ⚙ BRUSH-MONITOR
## DC Motor Condition Monitoring System — SECTOR-7

A professional industrial SCADA-style dashboard for real-time IoT motor health monitoring and predictive maintenance.

Built with Python · Streamlit · Plotly · MQTT · Machine Learning

---

## 📁 Folder Structure

```
BRUSH-MONITOR-Dashboard/
├── app.py                ← Main dashboard (run this)
├── model.joblib          ← Your trained ML model (YOU MUST ADD THIS)
├── requirements.txt      ← Python dependencies
├── run_dashboard.bat     ← Windows one-click launcher
└── README.md             ← This file
```

> ⚠️ **You must place your own `model.joblib` file in this folder.**
> Without it, the app will show a warning and skip ML-based health scoring.
> Enable DEMO MODE in the sidebar to use the dashboard without a model.

---

## 🚀 Quick Start

### Step 1 — Install Python
Download and install Python 3.11 from https://www.python.org/downloads/
✅ Make sure to check **"Add Python to PATH"** during installation.

### Step 2 — Install Dependencies
Open a terminal in this folder and run:
```
pip install -r requirements.txt
```

### Step 3 — Run the Dashboard

**Option A — Double-click:**
```
run_dashboard.bat
```

**Option B — Terminal:**
```
streamlit run app.py
```

The dashboard opens automatically at: http://localhost:8501

---

## 🖥️ Dashboard Sections

| Section | Description |
|---------|-------------|
| **A — Motor Health** | Semicircular gauge with ML-based health index (0–100%) |
| **B — Sensor Cards** | Current, Vibration, Temperature, Voltage with live sparklines |
| **C — Telemetry Graphs** | 5 interactive Plotly time-series charts with threshold lines |
| **D — Condition Analysis** | Intelligent analysis with MEASURED / POSSIBLE / CONFIRMED tags |
| **E — System Status** | MQTT, ESP32, model, and telemetry connectivity status |
| **F — Event Log** | Auto-generated events when thresholds are exceeded |

---

## 🔌 MQTT Configuration

Default settings (edit in `app.py` if needed):
- **Broker:** `127.0.0.1:1883`
- **Topic:** `motor/features`

Expected JSON payload from ESP32:
```json
{
  "current_mean": 0.28,
  "vib_rms": 0.015,
  "temp_c": 31.5,
  "volt": 12.0
}
```

---

## ⬡ Demo Mode

If you don't have an ESP32 connected, enable **DEMO MODE** in the sidebar.
It generates realistic simulated sensor data so you can explore all dashboard features.

---

## 🎨 Design

- Theme: Industrial SCADA — Black, White, Deep Cobalt Blue
- Charts: Plotly (interactive, with hover tooltips)
- Animations: Pulsing MQTT status dots, live sparklines, gauge needle

---

## 📦 Requirements

- Python 3.10 or 3.11
- See `requirements.txt` for all packages
