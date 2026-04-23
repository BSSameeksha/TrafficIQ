# app.py
import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
import folium
from folium.plugins import MarkerCluster, HeatMap
from streamlit_folium import st_folium
from datetime import datetime
import time
import os
from dotenv import load_dotenv
from congestion_propagation import simulate_propagation, propagation_summary
from traffic_data import get_city_traffic, get_city_incidents, get_simulated_signal_data
from traffic_model import load_or_train, predict_all, optimize_signal_timing
from signal_simulation import simulate_city_signals, city_signal_summary
from route_optimizer import find_best_route, get_network
from data_logger import (
    log_session, load_history, load_sessions,
    get_city_history, get_hourly_profile,
    get_segment_trend, history_stats,
    export_for_retraining,
)
from carbon_estimator import multi_city_emissions, emission_grade
from incident_classifier import multi_city_incident_risk
from resilience_score import multi_city_resilience, rank_cities
from forecast_engine import city_forecast, forecast_summary
from city_health import multi_city_health, national_health_summary
from report_generator import generate_pdf_report

load_dotenv()

# ─────────────────────────────────────────
# PAGE CONFIG
# ─────────────────────────────────────────
st.set_page_config(
    page_title="TrafficAI — India",
    page_icon="🚦",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─────────────────────────────────────────
# STYLING
# ─────────────────────────────────────────
st.markdown("""
<style>
    .main { background-color: #0e1117; }
    .block-container { padding-top: 1.5rem; }
    .metric-card {
        background: #1c1f26;
        border-radius: 12px;
        padding: 1rem 1.2rem;
        border-left: 4px solid #00FFAA;
        margin-bottom: 0.5rem;
    }
    .section-header {
        font-size: 1.2rem;
        font-weight: 700;
        color: #00FFAA;
        border-bottom: 1px solid #2a2d36;
        padding-bottom: 4px;
        margin-bottom: 12px;
    }
    .risk-low    { color: #00FFAA; font-weight: bold; }
    .risk-medium { color: #FFD700; font-weight: bold; }
    .risk-high   { color: #FF4B4B; font-weight: bold; }
    .stButton>button {
        background: linear-gradient(135deg, #00FFAA, #00bfff);
        color: #000;
        font-weight: 700;
        border-radius: 8px;
        border: none;
        padding: 0.5rem 1.5rem;
    }
</style>
""", unsafe_allow_html=True)

# ─────────────────────────────────────────
# CONSTANTS
# ─────────────────────────────────────────
CITIES = {
    "Delhi":               (28.6139, 77.2090),
    "Mumbai":              (19.0760, 72.8777),
    "Bengaluru":           (12.9716, 77.5946),
    "Hyderabad":           (17.3850, 78.4867),
    "Chennai":             (13.0827, 80.2707),
    "Kolkata":             (22.5726, 88.3639),
    "Pune":                (18.5204, 73.8567),
    "Ahmedabad":           (23.0225, 72.5714),
    "Lucknow":             (26.8467, 80.9462),
    "Jaipur":              (26.9124, 75.7873),
    "Bhopal":              (23.2599, 77.4126),
    "Patna":               (25.5941, 85.1376),
    "Raipur":              (21.2514, 81.6296),
    "Ranchi":              (23.3441, 85.3096),
    "Bhubaneswar":         (20.2961, 85.8245),
    "Guwahati":            (26.1445, 91.7362),
    "Thiruvananthapuram":  (8.5241,  76.9366),
    "Panaji":              (15.4909, 73.8278),
    "Shimla":              (31.1048, 77.1734),
    "Dehradun":            (30.3165, 78.0322),
    "Chandigarh":          (30.7333, 76.7794),
    "Imphal":              (24.8170, 93.9368),
    "Shillong":            (25.5788, 91.8933),
    "Aizawl":              (23.7271, 92.7176),
    "Kohima":              (25.6751, 94.1086),
    "Itanagar":            (27.0844, 93.6053),
    "Agartala":            (23.8315, 91.2868),
    "Gangtok":             (27.3389, 88.6065),
    "Dispur":              (26.1433, 91.7898),
    "Port Blair":          (11.6234, 92.7265),
    "Silvassa":            (20.2740, 73.0169),
    "Daman":               (20.3974, 72.8328),
    "Kavaratti":           (10.5669, 72.6420),
    "Puducherry":          (11.9416, 79.8083),
    "Leh":                 (34.1526, 77.5771),
    "Srinagar":            (34.0837, 74.7973),
    # Major cities additions
    "Visakhapatnam":   (17.6868, 83.2185),
    "Vijayawada":      (16.5062, 80.6480),
    "Tirupati":        (13.6288, 79.4192),
    "Warangal":        (17.9784, 79.5941),
    "Coimbatore":      (11.0168, 76.9558),
    "Madurai":         (9.9252,  78.1198),
    "Salem":           (11.6643, 78.1460),
    "Tiruchirappalli": (10.7905, 78.7047),
    "Mysuru":          (12.2958, 76.6394),
    "Mangaluru":       (12.9141, 74.8560),
    "Hubballi":        (15.3647, 75.1240),
    "Nagpur":          (21.1458, 79.0882),
    "Nashik":          (19.9975, 73.7898),
    "Aurangabad":      (19.8762, 75.3433),
    "Solapur":         (17.6599, 75.9064),
    "Surat":           (21.1702, 72.8311),
    "Vadodara":        (22.3072, 73.1812),
    "Rajkot":          (22.3039, 70.8022),
    "Jodhpur":         (26.2389, 73.0243),
    "Udaipur":         (24.5854, 73.7125),
    "Kota":            (25.2138, 75.8648),
    "Kanpur":          (26.4499, 80.3319),
    "Agra":            (27.1767, 78.0081),
    "Varanasi":        (25.3176, 82.9739),
    "Prayagraj":       (25.4358, 81.8463),
    "Meerut":          (28.9845, 77.7064),
    "Asansol":         (23.6889, 86.9661),
    "Siliguri":        (26.7271, 88.3953),
    "Indore":          (22.7196, 75.8577),
    "Jabalpur":        (23.1815, 79.9864),
    "Gwalior":         (26.2183, 78.1828),
    "Ludhiana":        (30.9010, 75.8573),
    "Amritsar":        (31.6340, 74.8723),
    "Faridabad":       (28.4089, 77.3178),
    "Gurugram":        (28.4595, 77.0266),
    "Gaya":            (24.7955, 85.0002),
    "Dhanbad":         (23.7957, 86.4304),
    "Cuttack":         (20.4625, 85.8828),
    "Rourkela":        (22.2604, 84.8536),
    "Kochi":           (9.9312,  76.2673),
    "Kozhikode":       (11.2588, 75.7804),
    "Thrissur":        (10.5276, 76.2144),
}

CONGESTION_COLOR = {
    "Low":      "#00FFAA",
    "Moderate": "#FFD700",
    "High":     "#FF4B4B",
}

SIGNAL_COLOR = {
    "GREEN":  "#00FFAA",
    "YELLOW": "#FFD700",
    "RED":    "#FF4B4B",
}

# ─────────────────────────────────────────
# SESSION STATE
# ─────────────────────────────────────────
for key in ["city_data", "city_incidents", "city_signals",
            "ml_predictions", "last_updated", "models_loaded"]:
    if key not in st.session_state:
        st.session_state[key] = None

# ─────────────────────────────────────────
# LOAD MODELS (once)
# ─────────────────────────────────────────
@st.cache_resource(show_spinner="🧠 Loading ML models...")
def load_models():
    return load_or_train()

models = load_models()

# ─────────────────────────────────────────
# SIDEBAR
# ─────────────────────────────────────────
with st.sidebar:
    st.markdown("## 🚦 TrafficAI India")
    st.markdown("*Multi-city real-time traffic intelligence*")
    st.divider()

    mode = st.radio("Dashboard Mode",
                    ["Single City", "Multi-City Comparison"],
                    index=0)

    if mode == "Single City":
        selected_city = st.selectbox("Select City", list(CITIES.keys()))
        cities_to_fetch = [selected_city]
    else:
        cities_to_fetch = st.multiselect(
            "Select Cities to Compare",
            list(CITIES.keys()),
            default=list(CITIES.keys()),
        )

    st.divider()
    st.markdown("### ⚙️ Display Options")
    show_signals     = st.toggle("Show Signal Layer",     value=True)
    show_incidents   = st.toggle("Show Incident Markers", value=True)
    show_heatmap     = st.toggle("Show Congestion Heatmap", value=True)
    show_ml_details  = st.toggle("Show ML Model Details", value=False)

    st.divider()
    fetch_btn = st.button("🚀 Fetch Live Traffic Data", use_container_width=True)

    st.divider()
    st.markdown("### 📋 About")
    st.caption(
        "Data: TomTom Traffic API\n\n"
        "Models: RandomForest · XGBoost · IsolationForest\n\n"
        "Signal optimization: Rule-based heuristic"
    )
    # ── PDF REPORT EXPORT ────────────────────
    if st.session_state.ml_predictions:
        st.divider()
        st.markdown("### 📄 Export Report")

        if st.button("📄 Generate PDF Report",
                     use_container_width=True):
            with st.spinner("Generating PDF report..."):
                try:
                    from incident_classifier import (
                        multi_city_incident_risk
                    )
                    from carbon_estimator import (
                        multi_city_emissions, emission_grade
                    )
                    from resilience_score import (
                        multi_city_resilience, rank_cities
                    )
                    from city_health import (
                        multi_city_health,
                        national_health_summary,
                    )

                    _inc_risk  = multi_city_incident_risk(
                        st.session_state.city_incidents
                    )
                    _emissions = multi_city_emissions(
                        st.session_state.ml_predictions
                    )
                    _resilience = multi_city_resilience(
                        ml_predictions =
                            st.session_state.ml_predictions,
                        city_signals   =
                            st.session_state.city_signals,
                        city_incidents =
                            st.session_state.city_incidents,
                        incident_risk  = _inc_risk,
                    )
                    _ranked    = rank_cities(_resilience)
                    _health    = multi_city_health(
                        st.session_state.ml_predictions,
                        _inc_risk,
                    )
                    _nat_sum   = national_health_summary(_health)

                    pdf_bytes  = generate_pdf_report(
                        ml_predictions  =
                            st.session_state.ml_predictions,
                        city_incidents  =
                            st.session_state.city_incidents,
                        city_signals    =
                            st.session_state.city_signals,
                        health_data     = _health,
                        resilience_data = _resilience,
                        ranked          = _ranked,
                        emission_data   = _emissions,
                        nat_summary     = _nat_sum,
                        incident_risk   = _inc_risk,
                        session_id      = st.session_state.get(
                            "session_id", "N/A"
                        ),
                    )

                    st.download_button(
                        label     = "⬇️ Download PDF Report",
                        data      = pdf_bytes,
                        file_name = (
                            f"TrafficAI_Report_"
                            f"{datetime.now().strftime('%Y%m%d_%H%M')}"
                            f".pdf"
                        ),
                        mime      = "application/pdf",
                        use_container_width=True,
                    )
                    st.success("✅ PDF ready!")

                except Exception as e:
                    st.error(f"PDF generation failed: {e}")

# ─────────────────────────────────────────
# HEADER
# ─────────────────────────────────────────
st.markdown(
    "<h1 style='text-align:center;color:#00FFAA;'>"
    "🚦 TrafficAI — India</h1>",
    unsafe_allow_html=True,
)
st.markdown(
    "<p style='text-align:center;color:#aaa;'>"
    "Real-time traffic intelligence · ML predictions · Signal optimization"
    "</p>",
    unsafe_allow_html=True,
)
st.markdown(
    f"<p style='text-align:center;color:#555;font-size:0.85rem;'>"
    f"System time: {datetime.now().strftime('%d %b %Y  %H:%M:%S')}</p>",
    unsafe_allow_html=True,
)
st.divider()

# ─────────────────────────────────────────
# DATA FETCH
# ─────────────────────────────────────────
if fetch_btn and cities_to_fetch:
    progress = st.progress(0, text="Initialising...")
    city_data      = {}
    city_incidents = {}
    city_signals   = {}
    ml_predictions = {}

    total = len(cities_to_fetch)
    for i, city in enumerate(cities_to_fetch):
        progress.progress((i / total) * 0.6,
                          text=f"Fetching traffic flow — {city}...")
        segments = get_city_traffic(city)
        city_data[city] = segments

        progress.progress((i / total) * 0.6 + 0.1,
                          text=f"Fetching incidents — {city}...")
        city_incidents[city] = get_city_incidents(city)

        progress.progress((i / total) * 0.6 + 0.2,
                          text=f"Loading signal data — {city}...")
        city_signals[city] = get_simulated_signal_data(city)

        # ML predictions per segment
        preds = []
        for seg in segments:
            inc_count = len(city_incidents[city])
            p = predict_all(
                models,
                city,
                seg["current_speed"],
                seg["free_flow_speed"],
                seg["confidence"],
                inc_count,
            )
            preds.append({**seg, **p})
        ml_predictions[city] = preds
        time.sleep(0.1)

    progress.progress(1.0, text="✅ All data loaded!")
    time.sleep(0.5)
    progress.empty()

    st.session_state.city_data      = city_data
    st.session_state.city_incidents = city_incidents
    st.session_state.city_signals   = city_signals
    st.session_state.ml_predictions = ml_predictions
    st.session_state.last_updated   = datetime.now()
    # Auto-log every session to CSV
    session_id = log_session(
        ml_predictions,
        city_incidents,
        city_signals,
    )
    st.session_state.session_id = session_id
    st.toast(f"✅ Session logged: {session_id}", icon="💾")

# ─────────────────────────────────────────
# HELPER: city-level aggregates
# ─────────────────────────────────────────
def city_summary(preds: list) -> dict:
    if not preds:
        return {}
    avg_speed      = round(sum(p["current_speed"]   for p in preds) / len(preds), 1)
    avg_ffs        = round(sum(p["free_flow_speed"]  for p in preds) / len(preds), 1)
    avg_cong       = round(sum(p["congestion_pct"]   for p in preds) / len(preds), 1)
    avg_tti        = round(sum(p["tti"]              for p in preds) / len(preds), 3)
    avg_conf       = round(sum(p["confidence"]       for p in preds) / len(preds), 2)
    anomaly_count  = sum(1 for p in preds if p["is_anomaly"])
    dominant_class = max(set(p["class_label"] for p in preds),
                         key=lambda l: sum(1 for p in preds if p["class_label"] == l))
    return {
        "avg_speed":     avg_speed,
        "avg_ffs":       avg_ffs,
        "avg_cong":      avg_cong,
        "avg_tti":       avg_tti,
        "avg_conf":      avg_conf,
        "anomaly_count": anomaly_count,
        "dominant_class": dominant_class,
    }

# ─────────────────────────────────────────
# MAIN DISPLAY
# ─────────────────────────────────────────
if st.session_state.ml_predictions:

    ml_predictions = st.session_state.ml_predictions
    city_incidents = st.session_state.city_incidents
    city_signals   = st.session_state.city_signals

    if st.session_state.last_updated:
        st.caption(
            f"Last updated: "
            f"{st.session_state.last_updated.strftime('%d %b %Y %H:%M:%S')}"
        )

    # ── TABS ──────────────────────────────
    tabs = st.tabs([
        "🗺️ Live Map",
        "📊 City Analytics",
        "🤖 ML Insights",
        "🚦 Signal Control",
        "⚠️ Incidents",
        "📈 Forecast",
        "🛣️ Route Optimizer",
        "🗃️ Data Explorer",
        "🏙️ City Health",
        "📖 Methodology",
    ])

    # ════════════════════════════════════════
    # TAB 1 — LIVE MAP
    # ════════════════════════════════════════
    with tabs[0]:
        st.markdown('<p class="section-header">Live Traffic Map</p>',
                    unsafe_allow_html=True)

        all_lats = [CITIES[c][0] for c in ml_predictions]
        all_lons = [CITIES[c][1] for c in ml_predictions]
        center   = [sum(all_lats)/len(all_lats), sum(all_lons)/len(all_lons)]

        m = folium.Map(location=center, zoom_start=5,
                       tiles="CartoDB dark_matter")

        heat_data = []
        marker_cluster = MarkerCluster().add_to(m)

        for city, preds in ml_predictions.items():
            for p in preds:
                color = (
                    "green"  if p["class_label"] == "Low"      else
                    "orange" if p["class_label"] == "Moderate" else
                    "red"
                )
                # Congestion marker
                folium.CircleMarker(
                    location=[p["lat"], p["lon"]],
                    radius=10,
                    color=color,
                    fill=True,
                    fill_opacity=0.8,
                    popup=folium.Popup(
                        f"<b>{city} — {p['label']}</b><br>"
                        f"Speed: {p['current_speed']} km/h<br>"
                        f"Free Flow: {p['free_flow_speed']} km/h<br>"
                        f"Congestion: {p['congestion_pct']}%<br>"
                        f"ML Class: {p['class_label']}<br>"
                        f"TTI: {p['tti']}<br>"
                        f"Anomaly: {'⚠️ Yes' if p['is_anomaly'] else '✅ No'}",
                        max_width=220,
                    ),
                    tooltip=f"{city}: {p['label']} — {p['class_label']}",
                ).add_to(m)

                # Heatmap data point weighted by congestion
                if show_heatmap:
                    heat_data.append(
                        [p["lat"], p["lon"], p["congestion_pct"] / 100]
                    )

            # Signal markers
            if show_signals and city in city_signals:
                for sig in city_signals[city]:
                    sig_color = (
                        "green"  if sig["state"] == "GREEN"  else
                        "orange" if sig["state"] == "YELLOW" else
                        "red"
                    )
                    folium.Marker(
                        location=[sig["lat"], sig["lon"]],
                        icon=folium.Icon(
                            color=sig_color,
                            icon="traffic-light",
                            prefix="fa",
                        ),
                        popup=folium.Popup(
                            f"<b>Signal: {sig['junction']}</b><br>"
                            f"State: {sig['state']}<br>"
                            f"Green: {sig['green_duration']}s  "
                            f"Red: {sig['red_duration']}s<br>"
                            f"Queue: ~{sig['queue_length']} vehicles",
                            max_width=200,
                        ),
                        tooltip=f"Signal — {sig['junction']}: {sig['state']}",
                    ).add_to(marker_cluster)

            # Incident markers
            if show_incidents and city in city_incidents:
                for inc in city_incidents[city]:
                    coords = inc.get("coordinates", [])
                    # TomTom may return nested coords [[lon,lat]] or flat [lon,lat]
                    if coords:
                        flat = coords[0] if isinstance(coords[0], list) else coords
                        if len(flat) >= 2:
                            inc_lat = flat[1]
                            inc_lon = flat[0]
                            if not (isinstance(inc_lat, (int, float)) and
                                    isinstance(inc_lon, (int, float))):
                                continue
                        else:
                            continue
                    else:
                        continue
                    if coords:
                        folium.Marker(
                            location=[inc_lat, inc_lon],
                            icon=folium.Icon(
                                color="red", icon="exclamation-triangle",
                                prefix="fa"
                            ),
                            popup=folium.Popup(
                                f"<b>Incident — {city}</b><br>"
                                f"Type: {inc['type']}<br>"
                                f"Category: {inc['category']}<br>"
                                f"Description: {inc['description']}<br>"
                                f"Delay: {inc['delay']}",
                                max_width=220,
                            ),
                            tooltip=f"⚠️ Incident: {inc['description']}",
                        ).add_to(m)

        if show_heatmap and heat_data:
            HeatMap(heat_data, radius=25, blur=15,
                    gradient={"0.4": "blue", "0.65": "yellow", "1": "red"}
                    ).add_to(m)

        st_folium(m, width=None, height=560, returned_objects=[])

        # ── CONGESTION PROPAGATION ──────────────────
        st.divider()
        st.markdown('<p class="section-header">🌊 Congestion Propagation Simulator</p>',
                    unsafe_allow_html=True)

        prop_city = st.selectbox(
            "Select city to simulate propagation",
            list(ml_predictions.keys()),
            key="prop_city_select"
        )
        prop_steps = st.slider(
            "Simulation steps (each step = 15 minutes)",
            min_value=1, max_value=5, value=3,
            key="prop_steps_slider"
        )

        if st.button("▶ Run Propagation Simulation", key="prop_btn"):
            raw_segs = st.session_state.city_data.get(prop_city, [])

            if not raw_segs:
                st.warning("No segment data available for this city.")
            else:
                history = simulate_propagation(raw_segs, prop_city, prop_steps)
                summary = propagation_summary(history)

                # ── STEP-BY-STEP ANIMATED MAP ──────────
                st.markdown(f"#### Propagation across {prop_steps} steps "
                            f"(T+0 = current, each step = +15 min)")

                step_tabs = st.tabs(
                    [f"T+{i*15} min" for i in range(prop_steps + 1)]
                )

                for step_idx, stab in enumerate(step_tabs):
                    with stab:
                        step_records = [
                            r for r in history if r["step"] == step_idx
                        ]
                        city_center = (
                            sum(r["lat"] for r in step_records) / len(step_records),
                            sum(r["lon"] for r in step_records) / len(step_records),
                        )
                        pm = folium.Map(
                            location=city_center,
                            zoom_start=12,
                            tiles="CartoDB dark_matter",
                        )

                        for rec in step_records:
                            c = rec["congestion_pct"]
                            color = (
                                "green"  if c < 33 else
                                "orange" if c < 66 else
                                "red"
                            )
                            folium.CircleMarker(
                                location=[rec["lat"], rec["lon"]],
                                radius=14,
                                color=color,
                                fill=True,
                                fill_opacity=0.85,
                                popup=folium.Popup(
                                    f"<b>{rec['label']}</b><br>"
                                    f"Congestion: {rec['congestion_pct']}%<br>"
                                    f"Step: T+{step_idx * 15} min",
                                    max_width=180,
                                ),
                                tooltip=(
                                    f"{rec['label']}: "
                                    f"{rec['congestion_pct']}%"
                                ),
                            ).add_to(pm)

                            # Draw propagation arrows between connected segs
                            folium.Marker(
                                location=[rec["lat"], rec["lon"]],
                                icon=folium.DivIcon(
                                    html=(
                                        f"<div style='font-size:10px;"
                                        f"color:white;font-weight:bold;"
                                        f"text-shadow:1px 1px 2px black'>"
                                        f"{rec['congestion_pct']}%</div>"
                                    ),
                                    icon_size=(50, 20),
                                ),
                            ).add_to(pm)

                        st_folium(pm, width=None, height=420,
                                  returned_objects=[],
                                  key=f"prop_map_{step_idx}")

                # ── SUMMARY TABLE ───────────────────────
                st.markdown("#### Segment Impact Summary")

                import pandas as pd
                rows = []
                for label, sv in summary["segments"].items():
                    rows.append({
                        "Segment":      label,
                        "Initial %":    sv["initial"],
                        "Peak %":       sv["peak"],
                        "Final %":      sv["final"],
                        "Δ Change":     sv["delta"],
                        "Worsened":     "⬆️ Yes" if sv["worsened"] else "✅ No",
                    })

                df_prop = pd.DataFrame(rows)
                st.dataframe(df_prop, use_container_width=True)

                # ── SPREAD RISK GAUGE ───────────────────
                spread_fig = go.Figure(go.Indicator(
                    mode="gauge+number+delta",
                    value=summary["spread_risk"],
                    title={"text": "Congestion Spread Risk %"},
                    delta={"reference": 50},
                    gauge={
                        "axis":  {"range": [0, 100]},
                        "bar":   {"color": "#FF4B4B"},
                        "steps": [
                            {"range": [0,  33], "color": "#1a3a1a"},
                            {"range": [33, 66], "color": "#3a3a1a"},
                            {"range": [66, 100],"color": "#3a1a1a"},
                        ],
                        "threshold": {
                            "line":  {"color": "#FFD700", "width": 3},
                            "thickness": 0.75,
                            "value": summary["spread_risk"],
                        },
                    },
                ))
                spread_fig.update_layout(
                    paper_bgcolor="#0e1117",
                    font_color="#aaa",
                    height=280,
                )
                st.plotly_chart(spread_fig, use_container_width=True)

                st.markdown(
                    f"**{summary['worsened_count']} of "
                    f"{summary['total_segments']} segments** "
                    f"show congestion worsening within "
                    f"{prop_steps * 15} minutes."
                )

    # ════════════════════════════════════════
    # TAB 2 — CITY ANALYTICS
    # ════════════════════════════════════════
    with tabs[1]:
        st.markdown('<p class="section-header">City-Level Analytics</p>',
                    unsafe_allow_html=True)

        summaries = {c: city_summary(ml_predictions[c])
                     for c in ml_predictions if ml_predictions[c]}

        if summaries:
            # KPI row
            cols = st.columns(len(summaries))
            for col, (city, s) in zip(cols, summaries.items()):
                clr = CONGESTION_COLOR.get(s["dominant_class"], "#aaa")
                col.markdown(
                    f"<div class='metric-card'>"
                    f"<b style='color:{clr}'>{city}</b><br>"
                    f"🚗 {s['avg_speed']} km/h avg<br>"
                    f"📊 {s['avg_cong']}% congestion<br>"
                    f"⏱️ TTI: {s['avg_tti']}<br>"
                    f"⚠️ {s['anomaly_count']} anomalies<br>"
                    f"<span style='color:{clr}'>{s['dominant_class']} traffic</span>"
                    f"</div>",
                    unsafe_allow_html=True,
                )

            st.divider()

            # Speed comparison bar chart
            df_compare = pd.DataFrame([
                {
                    "City":           c,
                    "Current Speed":  s["avg_speed"],
                    "Free Flow Speed": s["avg_ffs"],
                    "Congestion %":   s["avg_cong"],
                    "TTI":            s["avg_tti"],
                }
                for c, s in summaries.items()
            ])

            col1, col2 = st.columns(2)

            with col1:
                fig_speed = go.Figure()
                fig_speed.add_trace(go.Bar(
                    name="Current Speed",
                    x=df_compare["City"],
                    y=df_compare["Current Speed"],
                    marker_color="#00FFAA",
                ))
                fig_speed.add_trace(go.Bar(
                    name="Free Flow Speed",
                    x=df_compare["City"],
                    y=df_compare["Free Flow Speed"],
                    marker_color="#1c7ed6",
                    opacity=0.6,
                ))
                fig_speed.update_layout(
                    title="Average Speed vs Free Flow Speed",
                    barmode="group",
                    paper_bgcolor="#0e1117",
                    plot_bgcolor="#0e1117",
                    font_color="#aaa",
                    legend=dict(bgcolor="#0e1117"),
                )
                st.plotly_chart(fig_speed, use_container_width=True)

            with col2:
                fig_cong = px.bar(
                    df_compare, x="City", y="Congestion %",
                    color="Congestion %",
                    color_continuous_scale=["#00FFAA", "#FFD700", "#FF4B4B"],
                    title="Congestion Index by City",
                )
                fig_cong.update_layout(
                    paper_bgcolor="#0e1117",
                    plot_bgcolor="#0e1117",
                    font_color="#aaa",
                )
                st.plotly_chart(fig_cong, use_container_width=True)

            # TTI comparison
            fig_tti = go.Figure(go.Bar(
                x=df_compare["City"],
                y=df_compare["TTI"],
                marker_color="#a78bfa",
                text=df_compare["TTI"].round(2),
                textposition="outside",
            ))
            fig_tti.update_layout(
                title="Travel Time Index (TTI) by City  "
                      "— 1.0 = free flow, 2.0 = twice as slow",
                paper_bgcolor="#0e1117",
                plot_bgcolor="#0e1117",
                font_color="#aaa",
                yaxis_range=[0, max(df_compare["TTI"].max() * 1.3, 2.5)],
            )
            st.plotly_chart(fig_tti, use_container_width=True)

            # Segment-level detail table
            st.markdown("#### Segment-Level Detail")
            rows = []
            for city, preds in ml_predictions.items():
                for p in preds:
                    rows.append({
                        "City":          city,
                        "Segment":       p["label"],
                        "Speed (km/h)":  p["current_speed"],
                        "FFS (km/h)":    p["free_flow_speed"],
                        "Congestion %":  p["congestion_pct"],
                        "TTI":           p["tti"],
                        "ML Class":      p["class_label"],
                        "Confidence":    p["confidence"],
                        "Anomaly":       "⚠️" if p["is_anomaly"] else "✅",
                    })
            df_seg = pd.DataFrame(rows)
            st.dataframe(
                df_seg.style.applymap(
                    lambda v: "color:#FF4B4B" if v == "⚠️" else "",
                    subset=["Anomaly"]
                ),
                use_container_width=True,
                height=320,
            )

            # Export
            csv = df_seg.to_csv(index=False).encode()
            st.download_button(
                "⬇️ Export Segment Data (CSV)",
                csv,
                file_name=f"traffic_segments_{datetime.now().strftime('%Y%m%d_%H%M')}.csv",
                mime="text/csv",
            )
            # ════════════════════════════════════════
            # CARBON EMISSION ESTIMATOR
            # ════════════════════════════════════════
            st.divider()
            st.markdown(
                '<p class="section-header">'
                '🌿 Carbon Emission Estimator</p>',
                unsafe_allow_html=True,
            )
            st.caption(
                "Estimates CO₂ emissions per road segment based on "
                "real-time speed and congestion. Shows excess emissions "
                "caused by congestion and the saving potential of "
                "AI signal optimisation."
            )

            emission_data = multi_city_emissions(ml_predictions)

            if emission_data:
                # ── CITY EMISSION OVERVIEW ───────────
                st.markdown("#### City Emission Overview")
                em_cols = st.columns(len(emission_data))

                for col, (city, em) in zip(em_cols, emission_data.items()):
                    grade, gcolor, gdesc = emission_grade(em["emission_index"])
                    col.markdown(
                        f"<div class='metric-card' "
                        f"style='border-left:4px solid {gcolor}'>"
                        f"<b style='color:{gcolor}'>{city}</b><br>"
                        f"<span style='font-size:2rem;color:{gcolor}'>"
                        f"{grade}</span> "
                        f"<small style='color:#888'>{gdesc}</small><br><br>"
                        f"🏭 Total: <b>{em['total_co2_kg_hr']} kg/hr</b><br>"
                        f"⚠️ Excess: <b>{em['excess_co2_kg_hr']} kg/hr</b><br>"
                        f"🌱 Saving: <b>{em['saving_potential_hr']} kg/hr</b><br>"
                        f"🌳 Trees needed: <b>{em['trees_equivalent']}/day</b>"
                        f"</div>",
                        unsafe_allow_html=True,
                    )

                st.divider()

                # ── EMISSION INDEX COMPARISON ────────
                st.markdown("#### Emission Index by City")
                st.caption(
                    "100 = perfect free-flow emissions. "
                    "Higher = more CO₂ wasted due to congestion."
                )
                cities_em   = list(emission_data.keys())
                indices     = [emission_data[c]["emission_index"]
                               for c in cities_em]
                grades_list = [emission_grade(i)[0] for i in indices]
                colors_list = [emission_grade(i)[1] for i in indices]

                fig_ei = go.Figure(go.Bar(
                    x            = cities_em,
                    y            = indices,
                    marker_color = colors_list,
                    text         = [f"{i} ({g})"
                                    for i, g in zip(indices, grades_list)],
                    textposition = "outside",
                ))
                fig_ei.add_hline(
                    y          = 100,
                    line_dash  = "dash",
                    line_color = "#00FFAA",
                    annotation_text = "Free-flow baseline",
                )
                fig_ei.update_layout(
                    title        = "Congestion Emission Index (lower = greener)",
                    yaxis_range  = [0, max(indices) * 1.2],
                    paper_bgcolor= "#0e1117",
                    plot_bgcolor = "#0e1117",
                    font_color   = "#aaa",
                )
                st.plotly_chart(fig_ei, use_container_width=True)

                st.divider()

                # ── SAVING POTENTIAL CHART ───────────
                st.markdown("#### 💡 CO₂ Saving Potential (with AI Signal Optimisation)")
                fig_save = go.Figure()
                fig_save.add_trace(go.Bar(
                    name         = "Excess CO₂ (kg/day)",
                    x            = cities_em,
                    y            = [emission_data[c]["excess_co2_kg_day"]
                                    for c in cities_em],
                    marker_color = "#FF4B4B",
                    opacity      = 0.85,
                ))
                fig_save.add_trace(go.Bar(
                    name         = "Saveable CO₂ (kg/day)",
                    x            = cities_em,
                    y            = [emission_data[c]["saving_potential_day"]
                                    for c in cities_em],
                    marker_color = "#00FFAA",
                    opacity      = 0.85,
                ))
                fig_save.update_layout(
                    barmode      = "group",
                    title        = "Daily Excess CO₂ vs Saving Potential",
                    yaxis_title  = "kg CO₂ per day",
                    paper_bgcolor= "#0e1117",
                    plot_bgcolor = "#0e1117",
                    font_color   = "#aaa",
                    legend       = dict(bgcolor="#0e1117"),
                )
                st.plotly_chart(fig_save, use_container_width=True)

                st.divider()

                # ── SEGMENT-LEVEL BREAKDOWN ──────────
                st.markdown("#### Segment-Level Emission Breakdown")
                em_city_sel = st.selectbox(
                    "Select city for segment detail",
                    cities_em,
                    key="em_city_sel",
                )
                seg_em_data = emission_data[em_city_sel]["segments"]
                if seg_em_data:
                    df_em = pd.DataFrame(seg_em_data)[[
                        "label", "current_speed", "congestion_pct",
                        "rate_per_vehicle", "total_co2_kg_hr",
                        "excess_co2_kg_hr", "excess_pct",
                    ]]
                    df_em.columns = [
                        "Segment", "Speed (km/h)", "Congestion %",
                        "Rate (g CO₂/km)", "Total CO₂ (kg/hr)",
                        "Excess CO₂ (kg/hr)", "Excess %",
                    ]
                    st.dataframe(df_em, use_container_width=True)

                    # Segment emission bar chart
                    fig_seg_em = go.Figure()
                    fig_seg_em.add_trace(go.Bar(
                        name         = "Total CO₂",
                        x            = df_em["Segment"],
                        y            = df_em["Total CO₂ (kg/hr)"],
                        marker_color = "#FF8C00",
                    ))
                    fig_seg_em.add_trace(go.Bar(
                        name         = "Excess CO₂",
                        x            = df_em["Segment"],
                        y            = df_em["Excess CO₂ (kg/hr)"],
                        marker_color = "#FF4B4B",
                    ))
                    fig_seg_em.update_layout(
                        barmode      = "group",
                        title        = f"{em_city_sel} — Per-Segment Emissions",
                        yaxis_title  = "kg CO₂ / hour",
                        paper_bgcolor= "#0e1117",
                        plot_bgcolor = "#0e1117",
                        font_color   = "#aaa",
                        legend       = dict(bgcolor="#0e1117"),
                    )
                    st.plotly_chart(fig_seg_em, use_container_width=True)

                    # Export
                    csv_em = df_em.to_csv(index=False).encode()
                    st.download_button(
                        "⬇️ Export Emission Data (CSV)",
                        csv_em,
                        file_name=(
                            f"emissions_{em_city_sel}_"
                            f"{datetime.now().strftime('%Y%m%d_%H%M')}.csv"
                        ),
                        mime="text/csv",
                    )
        # ════════════════════════════════════════
            # CITY RESILIENCE SCORE
            # ════════════════════════════════════════
            st.divider()
            st.markdown(
                '<p class="section-header">'
                '🏆 City Traffic Resilience Score (CTRS)</p>',
                unsafe_allow_html=True,
            )
            st.caption(
                "An original composite metric measuring each city's "
                "ability to absorb disruptions and return to normal "
                "traffic flow. Four dimensions: Recovery Speed, "
                "Network Redundancy, Incident Absorption, "
                "Signal Adaptability."
            )

            # Compute resilience — needs incident_risk from tab 5
            # so we compute it here too
            from incident_classifier import multi_city_incident_risk
            inc_risk_for_res = multi_city_incident_risk(city_incidents)

            resilience_data = multi_city_resilience(
                ml_predictions = ml_predictions,
                city_signals   = city_signals,
                city_incidents = city_incidents,
                incident_risk  = inc_risk_for_res,
            )
            ranked = rank_cities(resilience_data)

            if resilience_data:

                # ── LEADERBOARD ──────────────────────
                st.markdown("#### 🏅 City Resilience Leaderboard")
                for r in ranked:
                    bar_width = int(r["score"])
                    st.markdown(
                        f"<div style='margin-bottom:8px'>"
                        f"<span style='color:{r['grade_color']};"
                        f"font-weight:bold;font-size:1rem'>"
                        f"#{r['rank']} {r['city']}</span>"
                        f"<span style='color:#aaa;font-size:0.85rem'>"
                        f"  —  Score: {r['score']}  "
                        f"Grade: {r['grade']}</span><br>"
                        f"<div style='background:#1c1f26;"
                        f"border-radius:6px;height:14px;width:100%'>"
                        f"<div style='background:{r['grade_color']};"
                        f"width:{bar_width}%;height:14px;"
                        f"border-radius:6px'></div></div>"
                        f"</div>",
                        unsafe_allow_html=True,
                    )

                st.divider()

                # ── DIMENSION RADAR CHARTS ───────────
                st.markdown("#### Dimension Breakdown per City")

                res_city_sel = st.selectbox(
                    "Select city for dimension detail",
                    list(resilience_data.keys()),
                    key="res_city_sel",
                )
                res = resilience_data[res_city_sel]

                rc1, rc2 = st.columns(2)

                with rc1:
                    # Radar chart
                    dims   = list(res["dimensions"].keys())
                    scores = list(res["dimensions"].values())
                    dims.append(dims[0])
                    scores.append(scores[0])

                    fig_radar = go.Figure(go.Scatterpolar(
                        r     = scores,
                        theta = dims,
                        fill  = "toself",
                        line  = dict(color=res["grade_color"], width=2),
                        fillcolor = res["grade_color"],
                        opacity   = 0.25,
                    ))
                    fig_radar.update_layout(
                        polar = dict(
                            radialaxis=dict(
                                visible=True,
                                range=[0, 100],
                                color="#aaa",
                            ),
                            bgcolor="#1c1f26",
                        ),
                        paper_bgcolor = "#0e1117",
                        font_color    = "#aaa",
                        title         = f"{res_city_sel} — CTRS Radar",
                        height        = 360,
                        showlegend    = False,
                    )
                    st.plotly_chart(fig_radar, use_container_width=True)

                with rc2:
                    # Score card
                    st.markdown(
                        f"<div class='metric-card' "
                        f"style='border-left:4px solid "
                        f"{res['grade_color']};margin-top:20px'>"
                        f"<b style='font-size:1.1rem;"
                        f"color:{res['grade_color']}'>"
                        f"{res_city_sel}</b><br><br>"
                        f"<span style='font-size:3rem;"
                        f"color:{res['grade_color']};font-weight:bold'>"
                        f"{res['composite']}</span>"
                        f"<span style='color:#aaa'> / 100</span><br>"
                        f"<span style='font-size:1.8rem;"
                        f"color:{res['grade_color']}'>"
                        f"Grade {res['grade']}</span><br><br>"
                        f"<i style='color:#aaa'>"
                        f"{res['interpretation']}</i><br><br>"
                        f"⏱️ Est. Recovery Time: "
                        f"<b>{res['recovery_time_min']} min</b><br><br>"
                        f"<small style='color:#555'>"
                        f"Recovery Speed: {res['dimensions']['Recovery Speed']}<br>"
                        f"Network Redundancy: "
                        f"{res['dimensions']['Network Redundancy']}<br>"
                        f"Incident Absorption: "
                        f"{res['dimensions']['Incident Absorption']}<br>"
                        f"Signal Adaptability: "
                        f"{res['dimensions']['Signal Adaptability']}"
                        f"</small></div>",
                        unsafe_allow_html=True,
                    )

                st.divider()

                # ── MULTI-CITY DIMENSION COMPARISON ──
                st.markdown("#### All Cities — Dimension Comparison")
                dim_names = [
                    "Recovery Speed", "Network Redundancy",
                    "Incident Absorption", "Signal Adaptability",
                ]
                city_names_res = list(resilience_data.keys())

                fig_dim = go.Figure()
                colors_dim = ["#00FFAA", "#1c7ed6", "#FFD700", "#a78bfa"]

                for dim, color in zip(dim_names, colors_dim):
                    fig_dim.add_trace(go.Bar(
                        name         = dim,
                        x            = city_names_res,
                        y            = [
                            resilience_data[c]["dimensions"][dim]
                            for c in city_names_res
                        ],
                        marker_color = color,
                        opacity      = 0.85,
                    ))

                fig_dim.update_layout(
                    barmode      = "group",
                    title        = "CTRS Dimension Scores by City",
                    yaxis_title  = "Score (0–100)",
                    yaxis_range  = [0, 110],
                    paper_bgcolor= "#0e1117",
                    plot_bgcolor = "#0e1117",
                    font_color   = "#aaa",
                    legend       = dict(bgcolor="#0e1117"),
                )
                st.plotly_chart(fig_dim, use_container_width=True)

                # ── EXPORT ───────────────────────────
                res_rows = []
                for r in ranked:
                    city_r = r["city"]
                    res_r  = resilience_data[city_r]
                    res_rows.append({
                        "Rank":               r["rank"],
                        "City":               city_r,
                        "CTRS Score":         r["score"],
                        "Grade":              r["grade"],
                        "Recovery Speed":
                            res_r["dimensions"]["Recovery Speed"],
                        "Network Redundancy":
                            res_r["dimensions"]["Network Redundancy"],
                        "Incident Absorption":
                            res_r["dimensions"]["Incident Absorption"],
                        "Signal Adaptability":
                            res_r["dimensions"]["Signal Adaptability"],
                        "Recovery Time (min)":
                            res_r["recovery_time_min"],
                        "Interpretation":
                            res_r["interpretation"],
                    })

                df_res = pd.DataFrame(res_rows)
                st.dataframe(df_res, use_container_width=True)

                csv_res = df_res.to_csv(index=False).encode()
                st.download_button(
                    "⬇️ Export Resilience Scores (CSV)",
                    csv_res,
                    file_name=(
                        f"resilience_scores_"
                        f"{datetime.now().strftime('%Y%m%d_%H%M')}.csv"
                    ),
                    mime="text/csv",
                )
            

    # ════════════════════════════════════════
    # TAB 3 — ML INSIGHTS
    # ════════════════════════════════════════
    with tabs[2]:
        st.markdown('<p class="section-header">ML Model Insights</p>',
                    unsafe_allow_html=True)

        for city, preds in ml_predictions.items():
            if not preds:
                continue
            s = city_summary(preds)
            st.markdown(f"#### {city}")

            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Avg TTI",           s["avg_tti"])
            c2.metric("Dominant Class",    s["dominant_class"])
            c3.metric("Anomalies Detected", s["anomaly_count"])
            c4.metric("Avg Confidence",    s["avg_conf"])

            # Probability stacked bar per segment
            fig_prob = go.Figure()
            seg_labels = [p["label"] for p in preds]
            for idx, label in enumerate(["Low", "Moderate", "High"]):
                fig_prob.add_trace(go.Bar(
                    name=label,
                    x=seg_labels,
                    y=[p["class_proba"][idx] for p in preds],
                    marker_color=CONGESTION_COLOR[label],
                ))
            fig_prob.update_layout(
                barmode="stack",
                title=f"{city} — Congestion Class Probability per Segment",
                paper_bgcolor="#0e1117",
                plot_bgcolor="#0e1117",
                font_color="#aaa",
                yaxis_title="Probability",
                legend=dict(bgcolor="#0e1117"),
            )
            st.plotly_chart(fig_prob, use_container_width=True)

            if show_ml_details:
                if "metrics" in models:
                    st.markdown("**Model Training Metrics**")
                    m = models["metrics"]
                    col1, col2 = st.columns(2)
                    col1.json(m.get("regressor", {}))
                    col2.json(m.get("classifier", {}).get("weighted avg", {}))

            st.divider()

    # ════════════════════════════════════════
    # TAB 4 — SIGNAL CONTROL
    # ════════════════════════════════════════
    with tabs[3]:
        st.markdown('<p class="section-header">🚦 Adaptive Signal Control Simulation</p>',
                    unsafe_allow_html=True)

        sig_city = st.selectbox(
            "Select city for signal simulation",
            list(city_signals.keys()),
            key="sig_city_select"
        )

        if st.button("▶ Run Signal Simulation", key="sig_sim_btn"):
            with st.spinner("Simulating signal cycles..."):
                sim_results = simulate_city_signals(
                    city        = sig_city,
                    signals     = city_signals[sig_city],
                    predictions = ml_predictions.get(sig_city, []),
                    incidents   = city_incidents.get(sig_city, []),
                )
                summary = city_signal_summary(sim_results)

            if not sim_results:
                st.warning("No signal data available.")
            else:
                # ── CITY-LEVEL KPIs ─────────────────────
                st.markdown(f"#### {sig_city} — Signal Optimisation Summary")
                k1, k2, k3, k4 = st.columns(4)
                k1.metric(
                    "Avg Queue Reduction",
                    f"{summary['avg_queue_reduction']} vehicles",
                    delta=f"-{summary['avg_queue_reduction']}",
                )
                k2.metric(
                    "Avg Wait Reduction",
                    f"{summary['avg_wait_reduction']} sec",
                    delta=f"-{summary['avg_wait_reduction']}",
                )
                k3.metric(
                    "Avg Efficiency Gain",
                    f"{summary['avg_efficiency_gain']}%",
                    delta=f"+{summary['avg_efficiency_gain']}%",
                )
                k4.metric(
                    "Junctions Simulated",
                    summary["junctions_simulated"],
                )

                # ── GREEN WAVE SCORE ────────────────────
                st.divider()
                st.markdown("#### 🌊 Green Wave Score")
                st.caption(
                    "Green Wave Score measures how smoothly traffic "
                    "can flow through consecutive junctions without stopping. "
                    "Higher = better coordination between signals."
                )
                gw_col1, gw_col2 = st.columns(2)
                with gw_col1:
                    gw_fig_before = go.Figure(go.Indicator(
                        mode  = "gauge+number",
                        value = summary["green_wave_before"],
                        title = {"text": "Before Optimisation"},
                        gauge = {
                            "axis":  {"range": [0, 100]},
                            "bar":   {"color": "#FF4B4B"},
                            "steps": [
                                {"range": [0,  40], "color": "#3a1a1a"},
                                {"range": [40, 70], "color": "#3a3a1a"},
                                {"range": [70, 100],"color": "#1a3a1a"},
                            ],
                        },
                    ))
                    gw_fig_before.update_layout(
                        paper_bgcolor="#0e1117",
                        font_color="#aaa",
                        height=260,
                    )
                    st.plotly_chart(gw_fig_before, use_container_width=True)

                with gw_col2:
                    gw_fig_after = go.Figure(go.Indicator(
                        mode  = "gauge+number",
                        value = summary["green_wave_after"],
                        title = {"text": "After Optimisation"},
                        gauge = {
                            "axis":  {"range": [0, 100]},
                            "bar":   {"color": "#00FFAA"},
                            "steps": [
                                {"range": [0,  40], "color": "#3a1a1a"},
                                {"range": [40, 70], "color": "#3a3a1a"},
                                {"range": [70, 100],"color": "#1a3a1a"},
                            ],
                        },
                    ))
                    gw_fig_after.update_layout(
                        paper_bgcolor="#0e1117",
                        font_color="#aaa",
                        height=260,
                    )
                    st.plotly_chart(gw_fig_after, use_container_width=True)

                # ── PER JUNCTION DETAIL ─────────────────
                st.divider()
                st.markdown("#### Per-Junction Simulation Results")

                for res in sim_results:
                    with st.expander(
                        f"🚦 {res['junction']}  —  "
                        f"Queue ↓{res['queue_reduction']} vehicles  |  "
                        f"Wait ↓{res['wait_reduction']}s  |  "
                        f"Efficiency +{res['efficiency_gain']}%"
                    ):
                        col_a, col_b = st.columns(2)

                        # Before/After queue chart
                        cycles_x = [f"Cycle {c['cycle']}"
                                    for c in res["before"]["cycles"]]

                        with col_a:
                            fig_q = go.Figure()
                            fig_q.add_trace(go.Scatter(
                                x    = cycles_x,
                                y    = [c["queue_length"]
                                        for c in res["before"]["cycles"]],
                                name = "Current Timing",
                                mode = "lines+markers",
                                line = dict(color="#FF4B4B", width=2),
                            ))
                            fig_q.add_trace(go.Scatter(
                                x    = cycles_x,
                                y    = [c["queue_length"]
                                        for c in res["after"]["cycles"]],
                                name = "Optimised Timing",
                                mode = "lines+markers",
                                line = dict(color="#00FFAA", width=2),
                            ))
                            fig_q.update_layout(
                                title        = "Queue Length per Cycle",
                                xaxis_title  = "Signal Cycle",
                                yaxis_title  = "Vehicles in Queue",
                                paper_bgcolor= "#0e1117",
                                plot_bgcolor = "#0e1117",
                                font_color   = "#aaa",
                                legend       = dict(bgcolor="#0e1117"),
                                height       = 280,
                            )
                            st.plotly_chart(fig_q, use_container_width=True)

                        with col_b:
                            fig_w = go.Figure()
                            fig_w.add_trace(go.Bar(
                                x            = cycles_x,
                                y            = [c["avg_wait_sec"]
                                                for c in res["before"]["cycles"]],
                                name         = "Current Timing",
                                marker_color = "#FF4B4B",
                                opacity      = 0.8,
                            ))
                            fig_w.add_trace(go.Bar(
                                x            = cycles_x,
                                y            = [c["avg_wait_sec"]
                                                for c in res["after"]["cycles"]],
                                name         = "Optimised Timing",
                                marker_color = "#00FFAA",
                                opacity      = 0.8,
                            ))
                            fig_w.update_layout(
                                title        = "Avg Wait Time per Cycle (sec)",
                                xaxis_title  = "Signal Cycle",
                                yaxis_title  = "Wait Time (seconds)",
                                barmode      = "group",
                                paper_bgcolor= "#0e1117",
                                plot_bgcolor = "#0e1117",
                                font_color   = "#aaa",
                                legend       = dict(bgcolor="#0e1117"),
                                height       = 280,
                            )
                            st.plotly_chart(fig_w, use_container_width=True)

                        # Stats row
                        s1, s2, s3, s4 = st.columns(4)
                        s1.metric("Current Green",   f"{res['current_green']}s")
                        s2.metric("Optimised Green", f"{res['optimized_green']}s")
                        s3.metric("Final Queue (Before)", f"{res['before']['final_queue']}")
                        s4.metric("Final Queue (After)",  f"{res['after']['final_queue']}")
                        st.caption(f"⚙️ Reason: {res['opt_reason']}")

                # ── SUMMARY COMPARISON TABLE ────────────
                st.divider()
                st.markdown("#### Summary Comparison Table")
                table_rows = []
                for res in sim_results:
                    table_rows.append({
                        "Junction":          res["junction"],
                        "Current Green (s)": res["current_green"],
                        "Optimal Green (s)": res["optimized_green"],
                        "Queue Reduction":   res["queue_reduction"],
                        "Wait Reduction (s)":res["wait_reduction"],
                        "Efficiency Gain %": res["efficiency_gain"],
                        "GW Before":         res["green_wave_before"],
                        "GW After":          res["green_wave_after"],
                    })
                df_sig = pd.DataFrame(table_rows)
                st.dataframe(df_sig, use_container_width=True)

                csv_sig = df_sig.to_csv(index=False).encode()
                st.download_button(
                    "⬇️ Export Signal Simulation Data (CSV)",
                    csv_sig,
                    file_name=f"signal_simulation_{sig_city}_"
                              f"{datetime.now().strftime('%Y%m%d_%H%M')}.csv",
                    mime="text/csv",
                )
    # ════════════════════════════════════════
    # TAB 5 — INCIDENTS
    # ════════════════════════════════════════
    # ════════════════════════════════════════
    # TAB 5 — INCIDENTS
    # ════════════════════════════════════════
    with tabs[4]:
        st.markdown(
            '<p class="section-header">⚠️ Incident Monitor & Severity Classifier</p>',
            unsafe_allow_html=True,
        )

        # Run classifier across all cities
        incident_risk = multi_city_incident_risk(city_incidents)

        # ── CITY-LEVEL RISK OVERVIEW ─────────────
        st.markdown("#### City Incident Risk Overview")
        total_incidents = sum(
            v["summary"]["total"] for v in incident_risk.values()
        )
        st.metric("Total Active Incidents Detected", total_incidents)
        st.divider()

        risk_cols = st.columns(len(incident_risk))
        for col, (city, data) in zip(risk_cols, incident_risk.items()):
            s = data["summary"]
            col.markdown(
                f"<div class='metric-card' "
                f"style='border-left:4px solid {s['risk_color']}'>"
                f"<b style='color:{s['risk_color']}'>{city}</b><br>"
                f"<span style='font-size:1.4rem;color:{s['risk_color']}'>"
                f"{s['risk_level']} Risk</span><br><br>"
                f"🔴 Critical: <b>{s['critical']}</b><br>"
                f"🟡 Moderate: <b>{s['moderate']}</b><br>"
                f"🟢 Minor:    <b>{s['minor']}</b><br>"
                f"⏱️ Avg Clearance: <b>{s['avg_clearance']} min</b><br>"
                f"📊 Risk Score: <b>{s['risk_score']}/100</b>"
                f"</div>",
                unsafe_allow_html=True,
            )

        st.divider()

        # ── INCIDENT RISK RADAR CHART ────────────
        if len(incident_risk) > 1:
            st.markdown("#### Incident Risk Radar")
            cities_ir  = list(incident_risk.keys())
            risk_scores = [
                incident_risk[c]["summary"]["risk_score"]
                for c in cities_ir
            ]
            critical_counts = [
                incident_risk[c]["summary"]["critical"]
                for c in cities_ir
            ]
            clearance_avgs = [
                incident_risk[c]["summary"]["avg_clearance"]
                for c in cities_ir
            ]

            fig_radar = go.Figure()
            fig_radar.add_trace(go.Bar(
                name         = "Risk Score",
                x            = cities_ir,
                y            = risk_scores,
                marker_color = "#FF4B4B",
                opacity      = 0.85,
            ))
            fig_radar.add_trace(go.Bar(
                name         = "Avg Clearance (min)",
                x            = cities_ir,
                y            = clearance_avgs,
                marker_color = "#FFD700",
                opacity      = 0.85,
            ))
            fig_radar.update_layout(
                barmode      = "group",
                title        = "Incident Risk Score vs Avg Clearance Time",
                paper_bgcolor= "#0e1117",
                plot_bgcolor = "#0e1117",
                font_color   = "#aaa",
                legend       = dict(bgcolor="#0e1117"),
            )
            st.plotly_chart(fig_radar, use_container_width=True)

        st.divider()

        # ── PER CITY DETAIL ──────────────────────
        st.markdown("#### Per-City Incident Detail")
        for city, data in incident_risk.items():
            classified = data["classified"]
            summary    = data["summary"]

            with st.expander(
                f"{data['summary']['risk_color'] and '⚠️'} "
                f"{city}  —  {summary['total']} incident(s)  |  "
                f"Risk: {summary['risk_level']}  |  "
                f"Avg Clearance: {summary['avg_clearance']} min"
            ):
                if not classified:
                    st.success("✅ No active incidents detected.")
                    continue

                # Severity distribution donut
                sev_counts = [
                    summary["critical"],
                    summary["moderate"],
                    summary["minor"],
                ]
                if sum(sev_counts) > 0:
                    fig_donut = go.Figure(go.Pie(
                        labels    = ["Critical", "Moderate", "Minor"],
                        values    = sev_counts,
                        hole      = 0.55,
                        marker    = dict(
                            colors=["#FF4B4B", "#FFD700", "#00FFAA"]
                        ),
                        textinfo  = "label+percent",
                    ))
                    fig_donut.update_layout(
                        title        = f"{city} — Severity Distribution",
                        paper_bgcolor= "#0e1117",
                        font_color   = "#aaa",
                        height       = 280,
                        showlegend   = True,
                        legend       = dict(bgcolor="#0e1117"),
                    )
                    st.plotly_chart(fig_donut, use_container_width=True)

                # Incident table
                inc_rows = []
                for inc in classified:
                    inc_rows.append({
                        "Severity":      f"{inc['emoji']} {inc['severity']}",
                        "Type":          inc["incident_type"].title(),
                        "Description":   inc["description"],
                        "Category":      inc["category"],
                        "Delay":         inc["delay"],
                        "Clearance":     f"{inc['clearance_min']} min",
                        "Confidence":    f"{int(inc['confidence']*100)}%",
                        "Peak Hour":     "⚡ Yes" if inc["is_peak"] else "No",
                    })

                st.dataframe(
                    pd.DataFrame(inc_rows),
                    use_container_width=True,
                )

                # Export per city
                csv_inc = pd.DataFrame(inc_rows).to_csv(
                    index=False
                ).encode()
                st.download_button(
                    f"⬇️ Export {city} Incidents (CSV)",
                    csv_inc,
                    file_name=(
                        f"incidents_{city}_"
                        f"{datetime.now().strftime('%Y%m%d_%H%M')}.csv"
                    ),
                    mime="text/csv",
                    key=f"inc_export_{city}",
                )

        st.divider()

        # ── AI DECISION ENGINE ───────────────────
        st.markdown(
            '<p class="section-header">🤖 AI Decision Engine</p>',
            unsafe_allow_html=True,
        )

        for city, preds in ml_predictions.items():
            if not preds:
                continue
            s         = city_summary(preds)
            inc_data  = incident_risk.get(city, {})
            inc_sum   = inc_data.get("summary", {})
            inc_count = inc_sum.get("total", 0)

            risk = round(
                0.35 * s["avg_cong"] +
                0.25 * (s["avg_tti"] - 1) * 50 +
                0.25 * inc_sum.get("risk_score", 0) * 0.4 +
                0.15 * (1 - s["avg_conf"]) * 100,
                2,
            )
            risk = min(risk, 100)

            st.markdown(f"**{city}** — Composite Risk Score: `{risk}/100`")

            if risk > 70:
                st.error("🔴 HIGH RISK — Immediate intervention required")
                st.markdown(
                    "- 🚦 Extend green phases at congested junctions\n"
                    "- 🚔 Deploy traffic personnel\n"
                    "- 🚫 Restrict heavy vehicles\n"
                    "- 📢 Issue public advisory"
                )
            elif risk > 40:
                st.warning("🟡 MODERATE RISK — Preventive action advised")
                st.markdown(
                    "- 🛣️ Activate diversion routes\n"
                    "- 📢 Issue traffic advisory"
                )
            else:
                st.success("🟢 LOW RISK — Normal monitoring")

            if inc_sum.get("critical", 0) > 0:
                st.error(
                    f"⚠️ {inc_sum['critical']} critical incident(s) "
                    f"detected — estimated clearance "
                    f"{inc_sum['avg_clearance']} min"
                )

    # ════════════════════════════════════════
    # TAB 6 — FORECAST
    # ════════════════════════════════════════
    # ════════════════════════════════════════
    # TAB 6 — FORECAST
    # ════════════════════════════════════════
    with tabs[5]:
        st.markdown(
            '<p class="section-header">'
            '📈 Probabilistic 6-Hour Traffic Forecast</p>',
            unsafe_allow_html=True,
        )
        st.caption(
            "Forecast generated using Monte Carlo sampling (N=100) "
            "with calibrated input perturbations. Shaded bands show "
            "80% confidence intervals — wider bands indicate "
            "higher forecast uncertainty."
        )

        forecast_city = st.selectbox(
            "Select city to forecast",
            list(ml_predictions.keys()),
            key="forecast_city_sel",
        )

        n_hours = st.slider(
            "Forecast horizon (hours)",
            min_value=3,
            max_value=7,
            value=6,
            key="forecast_horizon_slider",
        )

        if st.button("▶ Generate Probabilistic Forecast",
                     key="forecast_btn"):
            with st.spinner(
                f"Running Monte Carlo simulation "
                f"for {forecast_city}..."
            ):
                fc_data = city_forecast(
                    models      = models,
                    city        = forecast_city,
                    predictions = ml_predictions[forecast_city],
                    incidents   = city_incidents.get(forecast_city, []),
                    n_hours     = n_hours,
                )
                fc_summary = forecast_summary(fc_data)

            if not fc_data:
                st.warning("No forecast data available.")
            else:
                # ── SUMMARY BANNER ───────────────────
                s1, s2, s3, s4 = st.columns(4)
                s1.metric("Peak Congestion Hour",
                          fc_summary["peak_hour"])
                s2.metric("Peak High-Cong Prob",
                          f"{fc_summary['peak_cong']:.1f}%")
                s3.metric("Best Travel Hour",
                          fc_summary["best_hour"])
                s4.metric("High Risk Hours",
                          len(fc_summary["high_risk_hours"]))

                if fc_summary["high_risk_hours"]:
                    st.warning(
                        f"⚠️ High congestion probability during: "
                        f"{', '.join(fc_summary['high_risk_hours'])}"
                    )

                st.divider()

                hours       = [f["hour_label"]  for f in fc_data]
                speed_mean  = [f["speed_mean"]  for f in fc_data]
                speed_lo    = [f["speed_lower"] for f in fc_data]
                speed_hi    = [f["speed_upper"] for f in fc_data]
                cong_mean   = [f["cong_mean"]   for f in fc_data]
                cong_lo     = [f["cong_lower"]  for f in fc_data]
                cong_hi     = [f["cong_upper"]  for f in fc_data]
                tti_mean    = [f["tti_mean"]    for f in fc_data]
                tti_lo      = [f["tti_lower"]   for f in fc_data]
                tti_hi      = [f["tti_upper"]   for f in fc_data]
                uncertainty = [f["uncertainty_level"] for f in fc_data]
                hcp         = [f["high_cong_prob"] * 100
                               for f in fc_data]

                # ── SPEED FORECAST WITH CI ───────────
                st.markdown("#### 🚗 Speed Forecast with Confidence Bands")
                fig_speed = go.Figure()

                # Upper bound fill
                fig_speed.add_trace(go.Scatter(
                    x          = hours + hours[::-1],
                    y          = speed_hi + speed_lo[::-1],
                    fill       = "toself",
                    fillcolor  = "rgba(0,255,170,0.12)",
                    line       = dict(color="rgba(0,0,0,0)"),
                    showlegend = True,
                    name       = "80% Confidence Band",
                ))
                # Upper bound line
                fig_speed.add_trace(go.Scatter(
                    x          = hours,
                    y          = speed_hi,
                    mode       = "lines",
                    line       = dict(color="#00FFAA", width=1,
                                      dash="dot"),
                    showlegend = False,
                    name       = "Upper Bound",
                ))
                # Lower bound line
                fig_speed.add_trace(go.Scatter(
                    x          = hours,
                    y          = speed_lo,
                    mode       = "lines",
                    line       = dict(color="#00FFAA", width=1,
                                      dash="dot"),
                    showlegend = False,
                    name       = "Lower Bound",
                ))
                # Mean prediction
                fig_speed.add_trace(go.Scatter(
                    x          = hours,
                    y          = speed_mean,
                    mode       = "lines+markers",
                    line       = dict(color="#00FFAA", width=3),
                    marker     = dict(size=8),
                    name       = "Mean Forecast",
                ))
                fig_speed.update_layout(
                    title        = (
                        f"{forecast_city} — "
                        f"Predicted Speed (km/h)"
                    ),
                    xaxis_title  = "Hour",
                    yaxis_title  = "Speed (km/h)",
                    paper_bgcolor= "#0e1117",
                    plot_bgcolor = "#0e1117",
                    font_color   = "#aaa",
                    legend       = dict(bgcolor="#0e1117"),
                )
                st.plotly_chart(fig_speed, use_container_width=True)

                # ── CONGESTION FORECAST WITH CI ──────
                st.markdown(
                    "#### 🚦 High-Congestion Probability "
                    "with Confidence Bands"
                )
                fig_cong = go.Figure()

                fig_cong.add_trace(go.Scatter(
                    x          = hours + hours[::-1],
                    y          = cong_hi + cong_lo[::-1],
                    fill       = "toself",
                    fillcolor  = "rgba(255,75,75,0.12)",
                    line       = dict(color="rgba(0,0,0,0)"),
                    showlegend = True,
                    name       = "80% Confidence Band",
                ))
                fig_cong.add_trace(go.Scatter(
                    x          = hours,
                    y          = cong_hi,
                    mode       = "lines",
                    line       = dict(color="#FF4B4B", width=1,
                                      dash="dot"),
                    showlegend = False,
                ))
                fig_cong.add_trace(go.Scatter(
                    x          = hours,
                    y          = cong_lo,
                    mode       = "lines",
                    line       = dict(color="#FF4B4B", width=1,
                                      dash="dot"),
                    showlegend = False,
                ))
                fig_cong.add_trace(go.Scatter(
                    x          = hours,
                    y          = cong_mean,
                    mode       = "lines+markers",
                    line       = dict(color="#FF4B4B", width=3),
                    marker     = dict(size=8),
                    name       = "Mean Forecast",
                ))
                # 50% threshold line
                fig_cong.add_hline(
                    y               = 50,
                    line_dash       = "dash",
                    line_color      = "#FFD700",
                    annotation_text = "High congestion threshold",
                )
                fig_cong.update_layout(
                    title        = (
                        f"{forecast_city} — "
                        f"High Congestion Probability (%)"
                    ),
                    xaxis_title  = "Hour",
                    yaxis_title  = "Probability (%)",
                    yaxis_range  = [0, 105],
                    paper_bgcolor= "#0e1117",
                    plot_bgcolor = "#0e1117",
                    font_color   = "#aaa",
                    legend       = dict(bgcolor="#0e1117"),
                )
                st.plotly_chart(fig_cong, use_container_width=True)

                # ── TTI FORECAST ─────────────────────
                st.markdown("#### ⏱️ Travel Time Index Forecast")
                fig_tti = go.Figure()

                fig_tti.add_trace(go.Scatter(
                    x          = hours + hours[::-1],
                    y          = tti_hi + tti_lo[::-1],
                    fill       = "toself",
                    fillcolor  = "rgba(167,139,250,0.12)",
                    line       = dict(color="rgba(0,0,0,0)"),
                    showlegend = True,
                    name       = "80% Confidence Band",
                ))
                fig_tti.add_trace(go.Scatter(
                    x          = hours,
                    y          = tti_mean,
                    mode       = "lines+markers",
                    line       = dict(color="#a78bfa", width=3),
                    marker     = dict(size=8),
                    name       = "Mean TTI",
                ))
                fig_tti.add_hline(
                    y               = 1.0,
                    line_dash       = "dash",
                    line_color      = "#00FFAA",
                    annotation_text = "Free-flow baseline (TTI=1.0)",
                )
                fig_tti.update_layout(
                    title        = (
                        f"{forecast_city} — "
                        f"Travel Time Index"
                    ),
                    xaxis_title  = "Hour",
                    yaxis_title  = "TTI",
                    paper_bgcolor= "#0e1117",
                    plot_bgcolor = "#0e1117",
                    font_color   = "#aaa",
                    legend       = dict(bgcolor="#0e1117"),
                )
                st.plotly_chart(fig_tti, use_container_width=True)

                # ── UNCERTAINTY TIMELINE ─────────────
                st.markdown("#### 🎯 Forecast Uncertainty by Hour")
                unc_colors = {
                    "Low":    "#00FFAA",
                    "Medium": "#FFD700",
                    "High":   "#FF4B4B",
                }
                fig_unc = go.Figure(go.Bar(
                    x            = hours,
                    y            = hcp,
                    marker_color = [
                        unc_colors.get(u, "#aaa")
                        for u in uncertainty
                    ],
                    text         = uncertainty,
                    textposition = "outside",
                ))
                fig_unc.update_layout(
                    title        = "High Congestion Probability % "
                                   "& Uncertainty Level per Hour",
                    xaxis_title  = "Hour",
                    yaxis_title  = "High Cong. Probability (%)",
                    yaxis_range  = [0, 110],
                    paper_bgcolor= "#0e1117",
                    plot_bgcolor = "#0e1117",
                    font_color   = "#aaa",
                )
                st.plotly_chart(fig_unc, use_container_width=True)

                # ── FORECAST TABLE ───────────────────
                st.markdown("#### 📋 Forecast Data Table")
                df_fc = pd.DataFrame([{
                    "Hour":           f["hour_label"],
                    "Speed Mean":     f["speed_mean"],
                    "Speed Lower":    f["speed_lower"],
                    "Speed Upper":    f["speed_upper"],
                    "Cong% Mean":     f["cong_mean"],
                    "Cong% Lower":    f["cong_lower"],
                    "Cong% Upper":    f["cong_upper"],
                    "TTI Mean":       f["tti_mean"],
                    "TTI Lower":      f["tti_lower"],
                    "TTI Upper":      f["tti_upper"],
                    "High Cong Prob": f"{f['high_cong_prob']*100:.1f}%",
                    "Uncertainty":    f["uncertainty_level"],
                } for f in fc_data])

                st.dataframe(df_fc, use_container_width=True)

                csv_fc = df_fc.to_csv(index=False).encode()
                st.download_button(
                    "⬇️ Export Forecast Data (CSV)",
                    csv_fc,
                    file_name=(
                        f"forecast_{forecast_city}_"
                        f"{datetime.now().strftime('%Y%m%d_%H%M')}.csv"
                    ),
                    mime="text/csv",
                )

                st.caption(
                    "Method: Monte Carlo sampling N=100 with "
                    "Gaussian speed perturbations (σ=8%), "
                    "confidence perturbations (σ=0.05), "
                    "and Poisson incident noise. "
                    "Bands show 10th–90th percentile range. "
                    "Uncertainty grows with forecast horizon."
                )
    # ════════════════════════════════════════
    # TAB 7 — ROUTE OPTIMIZER
    # ════════════════════════════════════════
    with tabs[6]:
        st.markdown('<p class="section-header">🛣️ Congestion-Aware Route Optimizer</p>',
                    unsafe_allow_html=True)
        st.caption(
            "Compares the shortest path vs the least-congested path "
            "using live TomTom data. Weights each road segment by its "
            "real-time congestion level to find the smartest route."
        )

        route_city = st.selectbox(
            "Select City",
            list(ml_predictions.keys()),
            key="route_city_sel"
        )

        city_preds = ml_predictions.get(route_city, [])
        seg_labels = [p["label"] for p in city_preds]

        if len(seg_labels) < 2:
            st.warning("Need at least 2 segments to compute a route.")
        else:
            col_src, col_tgt = st.columns(2)
            with col_src:
                source_seg = st.selectbox(
                    "📍 Origin Segment",
                    seg_labels,
                    index=0,
                    key="route_src"
                )
            with col_tgt:
                target_seg = st.selectbox(
                    "🏁 Destination Segment",
                    seg_labels,
                    index=len(seg_labels) - 1,
                    key="route_tgt"
                )

            if st.button("🔍 Find Best Route", key="route_btn"):
                if source_seg == target_seg:
                    st.warning("Origin and destination must be different.")
                else:
                    with st.spinner("Computing optimal route..."):
                        result = find_best_route(
                            city     = route_city,
                            segments = city_preds,
                            source   = source_seg,
                            target   = target_seg,
                        )

                    if not result["shortest"]["path"]:
                        st.error(
                            "No path found between selected segments. "
                            "Try a different combination."
                        )
                    else:
                        # ── RECOMMENDATION BANNER ───────────
                        rec = result["recommendation"]
                        if rec == "optimized":
                            st.success(
                                f"✅ Take the **Least Congested Route** — "
                                f"saves **{result['time_saved_min']} min** "
                                f"and avoids **{result['cong_reduction']}% "
                                f"extra congestion**"
                            )
                        else:
                            st.info(
                                "➡️ The shortest route is already "
                                "the least congested option."
                            )

                        # ── SIDE BY SIDE COMPARISON ──────────
                        st.divider()
                        st.markdown("#### Route Comparison")
                        r_col1, r_col2 = st.columns(2)

                        def route_card(col, label, data, color):
                            col.markdown(
                                f"<div class='metric-card' "
                                f"style='border-left:4px solid {color}'>"
                                f"<b style='color:{color}'>{label}</b><br><br>"
                                f"📏 Distance: <b>{data['total_dist']} km</b><br>"
                                f"⏱️ Est. Time: <b>{data['est_time_min']} min</b><br>"
                                f"🚦 Avg Congestion: <b>{data['avg_congestion']}%</b><br>"
                                f"🔢 Segments: <b>{len(data['path'])}</b>"
                                f"</div>",
                                unsafe_allow_html=True,
                            )

                        route_card(
                            r_col1,
                            "📍 Shortest Path",
                            result["shortest"],
                            "#1c7ed6",
                        )
                        route_card(
                            r_col2,
                            "🚀 Least Congested Path",
                            result["optimized"],
                            "#00FFAA",
                        )

                        # ── ROUTE MAP ────────────────────────
                        st.divider()
                        st.markdown("#### Route Visualisation on Map")

                        coord_map = {
                            p["label"]: (p["lat"], p["lon"])
                            for p in city_preds
                        }
                        city_center = list(CITIES[route_city])
                        route_map   = folium.Map(
                            location = city_center,
                            zoom_start=12,
                            tiles    ="CartoDB dark_matter",
                        )

                        # Draw shortest path — blue
                        short_coords = [
                            coord_map[l]
                            for l in result["shortest"]["path"]
                            if l in coord_map
                        ]
                        if len(short_coords) >= 2:
                            folium.PolyLine(
                                locations  = short_coords,
                                color      = "#1c7ed6",
                                weight     = 5,
                                opacity    = 0.8,
                                tooltip    = "Shortest Path",
                                dash_array = "8",
                            ).add_to(route_map)

                        # Draw optimized path — green
                        opt_coords = [
                            coord_map[l]
                            for l in result["optimized"]["path"]
                            if l in coord_map
                        ]
                        if len(opt_coords) >= 2:
                            folium.PolyLine(
                                locations = opt_coords,
                                color     = "#00FFAA",
                                weight    = 5,
                                opacity   = 0.9,
                                tooltip   = "Least Congested Path",
                            ).add_to(route_map)

                        # Origin marker
                        if source_seg in coord_map:
                            folium.Marker(
                                location = coord_map[source_seg],
                                icon     = folium.Icon(
                                    color="blue", icon="play", prefix="fa"
                                ),
                                tooltip  = f"Origin: {source_seg}",
                            ).add_to(route_map)

                        # Destination marker
                        if target_seg in coord_map:
                            folium.Marker(
                                location = coord_map[target_seg],
                                icon     = folium.Icon(
                                    color="green", icon="flag", prefix="fa"
                                ),
                                tooltip  = f"Destination: {target_seg}",
                            ).add_to(route_map)

                        # Segment congestion markers
                        for p in city_preds:
                            color = (
                                "green"  if p["congestion_pct"] < 33 else
                                "orange" if p["congestion_pct"] < 66 else
                                "red"
                            )
                            folium.CircleMarker(
                                location     = [p["lat"], p["lon"]],
                                radius       = 8,
                                color        = color,
                                fill         = True,
                                fill_opacity = 0.6,
                                tooltip      = (
                                    f"{p['label']}: "
                                    f"{p['congestion_pct']}% congestion"
                                ),
                            ).add_to(route_map)

                        st_folium(
                            route_map,
                            width           = None,
                            height          = 460,
                            returned_objects= [],
                            key             = "route_map_display",
                        )

                        # ── SEGMENT DETAIL TABLES ────────────
                        st.divider()
                        st.markdown("#### Segment-by-Segment Breakdown")

                        tab_short, tab_opt = st.tabs([
                            "📍 Shortest Path Segments",
                            "🚀 Optimised Path Segments",
                        ])

                        with tab_short:
                            st.dataframe(
                                pd.DataFrame(
                                    result["shortest"]["segment_details"]
                                ),
                                use_container_width=True,
                            )

                        with tab_opt:
                            st.dataframe(
                                pd.DataFrame(
                                    result["optimized"]["segment_details"]
                                ),
                                use_container_width=True,
                            )

                        # Export
                        export_data = {
                            "city":            route_city,
                            "source":          source_seg,
                            "target":          target_seg,
                            "shortest_path":   result["shortest"]["path"],
                            "optimized_path":  result["optimized"]["path"],
                            "time_saved_min":  result["time_saved_min"],
                            "cong_reduction":  result["cong_reduction"],
                            "timestamp":       datetime.now().isoformat(),
                        }
                        import json
                        st.download_button(
                            "⬇️ Export Route Data (JSON)",
                            json.dumps(export_data, indent=2),
                            file_name=(
                                f"route_{route_city}_"
                                f"{datetime.now().strftime('%Y%m%d_%H%M')}.json"
                            ),
                            mime="application/json",
                        )
    # ════════════════════════════════════════
    # TAB 8 — DATA EXPLORER
    # ════════════════════════════════════════
    with tabs[7]:
        st.markdown('<p class="section-header">🗃️ Historical Data Explorer</p>',
                    unsafe_allow_html=True)
        st.caption(
            "Every fetch session is automatically saved. "
            "Use this tab to explore trends, compare hours, "
            "and export clean data for ML retraining."
        )

        history_df = load_history()
        sessions   = load_sessions()

        if history_df.empty:
            st.info(
                "No historical data yet. "
                "Fetch traffic data to start building your dataset."
            )
        else:
            # ── OVERVIEW METRICS ────────────────────
            total_sessions = len(sessions)
            total_records  = len(history_df)
            cities_logged  = history_df["city"].nunique()
            date_from      = history_df["timestamp"].min()
            date_to        = history_df["timestamp"].max()

            m1, m2, m3, m4 = st.columns(4)
            m1.metric("Total Sessions",  total_sessions)
            m2.metric("Total Records",   total_records)
            m3.metric("Cities Logged",   cities_logged)
            m4.metric("Days of Data",
                      max(1, (pd.Timestamp(date_to) -
                               pd.Timestamp(date_from)).days + 1))

            st.divider()

            # ── CITY SELECTOR ───────────────────────
            explorer_city = st.selectbox(
                "Select city to explore",
                sorted(history_df["city"].unique().tolist()),
                key="explorer_city_sel",
            )
            city_df = get_city_history(explorer_city)

            if city_df.empty:
                st.warning(f"No data for {explorer_city} yet.")
            else:
                stats = history_stats(city_df)

                # ── STATS CARDS ──────────────────────
                st.markdown(f"#### {explorer_city} — Historical Statistics")
                sc1, sc2, sc3, sc4 = st.columns(4)
                sc1.metric("Avg Speed",
                           f"{stats.get('current_speed', {}).get('mean', 0)} km/h")
                sc2.metric("Avg Congestion",
                           f"{stats.get('congestion_pct', {}).get('mean', 0)}%")
                sc3.metric("Anomaly Rate",
                           f"{stats.get('anomaly_rate', 0)}%")
                sc4.metric("Peak Avg Congestion",
                           f"{stats.get('peak_avg_congestion', 0)}%")

                st.divider()

                # ── HOURLY PROFILE ───────────────────
                st.markdown("#### 🕐 Hourly Congestion Profile")
                st.caption(
                    "Shows average congestion % for each hour "
                    "of the day based on all logged sessions."
                )
                hourly = get_hourly_profile(explorer_city)
                if not hourly.empty:
                    fig_hourly = go.Figure()
                    fig_hourly.add_trace(go.Bar(
                        x            = hourly["hour"],
                        y            = hourly["avg_congestion"],
                        marker_color = [
                            "#FF4B4B" if (8 <= h <= 10 or 17 <= h <= 20)
                            else "#00FFAA"
                            for h in hourly["hour"]
                        ],
                        text         = hourly["avg_congestion"].round(1),
                        textposition = "outside",
                    ))
                    fig_hourly.update_layout(
                        xaxis_title  = "Hour of Day",
                        yaxis_title  = "Avg Congestion %",
                        yaxis_range  = [0, 100],
                        paper_bgcolor= "#0e1117",
                        plot_bgcolor = "#0e1117",
                        font_color   = "#aaa",
                        showlegend   = False,
                    )
                    st.plotly_chart(fig_hourly, use_container_width=True)
                    st.caption("🔴 Red bars = peak hours (8–10am, 5–8pm)")

                st.divider()

                # ── SEGMENT TREND ────────────────────
                st.markdown("#### 📉 Segment Congestion Over Time")
                seg_options = sorted(city_df["segment"].unique().tolist())
                selected_seg = st.selectbox(
                    "Select segment",
                    seg_options,
                    key="trend_seg_sel",
                )
                trend_df = get_segment_trend(explorer_city, selected_seg)
                if not trend_df.empty and len(trend_df) > 1:
                    fig_trend = go.Figure()
                    fig_trend.add_trace(go.Scatter(
                        x    = trend_df["timestamp"],
                        y    = trend_df["congestion_pct"],
                        mode = "lines+markers",
                        name = "Congestion %",
                        line = dict(color="#FF4B4B", width=2),
                    ))
                    fig_trend.add_trace(go.Scatter(
                        x    = trend_df["timestamp"],
                        y    = trend_df["current_speed"],
                        mode = "lines+markers",
                        name = "Speed (km/h)",
                        line = dict(color="#00FFAA", width=2),
                        yaxis= "y2",
                    ))
                    fig_trend.update_layout(
                        title        = f"{selected_seg} — Congestion & Speed Trend",
                        xaxis_title  = "Timestamp",
                        yaxis        = dict(
                            title="Congestion %",
                            color="#FF4B4B",
                        ),
                        yaxis2       = dict(
                            title     = "Speed (km/h)",
                            overlaying= "y",
                            side      = "right",
                            color     = "#00FFAA",
                        ),
                        paper_bgcolor= "#0e1117",
                        plot_bgcolor = "#0e1117",
                        font_color   = "#aaa",
                        legend       = dict(bgcolor="#0e1117"),
                    )
                    st.plotly_chart(fig_trend, use_container_width=True)
                else:
                    st.info(
                        "Only one session logged so far. "
                        "Fetch more sessions to see trends."
                    )

                st.divider()

                # ── PEAK VS OFF-PEAK ─────────────────
                st.markdown("#### 🌅 Peak vs Off-Peak Comparison")
                peak_df    = city_df[city_df["is_peak"] == True]
                offpeak_df = city_df[city_df["is_peak"] == False]

                pp1, pp2, pp3 = st.columns(3)
                pp1.metric(
                    "Peak Avg Congestion",
                    f"{round(peak_df['congestion_pct'].mean(), 1)}%"
                    if not peak_df.empty else "N/A"
                )
                pp2.metric(
                    "Off-Peak Avg Congestion",
                    f"{round(offpeak_df['congestion_pct'].mean(), 1)}%"
                    if not offpeak_df.empty else "N/A"
                )
                pp3.metric(
                    "Peak Records Logged",
                    len(peak_df)
                )

                st.divider()

                # ── SESSION LOG TABLE ────────────────
                st.markdown("#### 📋 Session Log")
                if sessions:
                    city_sessions = [
                        s for s in sessions
                        if explorer_city in s.get("cities", [])
                    ]
                    if city_sessions:
                        st.dataframe(
                            pd.DataFrame(city_sessions),
                            use_container_width=True,
                        )
                    else:
                        st.info(f"No sessions logged for {explorer_city} yet.")

                st.divider()

                # ── EXPORT BUTTONS ───────────────────
                st.markdown("#### ⬇️ Export Data")

                exp1, exp2 = st.columns(2)

                with exp1:
                    csv_history = city_df.to_csv(index=False).encode()
                    st.download_button(
                        f"⬇️ Export {explorer_city} History (CSV)",
                        csv_history,
                        file_name=(
                            f"{explorer_city}_history_"
                            f"{datetime.now().strftime('%Y%m%d')}.csv"
                        ),
                        mime="text/csv",
                    )

                with exp2:
                    retrain_df  = export_for_retraining()
                    csv_retrain = retrain_df.to_csv(index=False).encode()
                    st.download_button(
                        "⬇️ Export Full Dataset for ML Retraining (CSV)",
                        csv_retrain,
                        file_name=(
                            f"retrain_dataset_"
                            f"{datetime.now().strftime('%Y%m%d')}.csv"
                        ),
                        mime="text/csv",
                    )
    # ════════════════════════════════════════
    # TAB 9 — CITY HEALTH DASHBOARD
    # ════════════════════════════════════════
    with tabs[8]:
        st.markdown(
            '<p class="section-header">'
            '🏙️ National City Health Dashboard</p>',
            unsafe_allow_html=True,
        )
        st.caption(
            "Real-time Traffic Health Score (THS) for all monitored "
            "cities. Composite of congestion, speed ratio, incidents, "
            "anomalies and TTI. Higher = healthier traffic conditions."
        )

        from incident_classifier import multi_city_incident_risk
        inc_risk_health = multi_city_incident_risk(city_incidents)

        health_data = multi_city_health(
            ml_predictions = ml_predictions,
            incident_risk  = inc_risk_health,
        )
        nat_summary = national_health_summary(health_data)

        if not health_data:
            st.warning("No health data available.")
        else:
            # ── NATIONAL KPIs ────────────────────────
            st.markdown("#### 🌏 National Traffic Health Overview")
            nk1, nk2, nk3, nk4 = st.columns(4)
            nk1.metric("National Avg Health",
                       f"{nat_summary['national_avg']} / 100")
            nk2.metric("Healthiest City",
                       nat_summary["healthiest_city"],
                       delta=f"{nat_summary['healthiest_score']}")
            nk3.metric("Most Congested City",
                       nat_summary["worst_city"],
                       delta=f"{nat_summary['worst_score']}",
                       delta_color="inverse")
            nk4.metric("Cities Monitored",
                       nat_summary["total_cities"])

            st.divider()

            # ── HEALTH CARDS GRID ────────────────────
            st.markdown("#### City Health Cards")
            cities_health = list(health_data.keys())
            n_cols        = min(4, len(cities_health))
            rows          = [
                cities_health[i:i + n_cols]
                for i in range(0, len(cities_health), n_cols)
            ]

            for row in rows:
                cols = st.columns(n_cols)
                for col, city in zip(cols, row):
                    h = health_data[city]
                    col.markdown(
                        f"<div class='metric-card' "
                        f"style='border-left:4px solid {h['color']};'"
                        f">"
                        f"<b style='color:{h['color']}'>{city}</b><br>"
                        f"<span style='font-size:2rem;"
                        f"color:{h['color']};font-weight:bold'>"
                        f"{h['score']}</span>"
                        f"<span style='color:#aaa'>/100</span> "
                        f"<span style='color:{h['color']}'>"
                        f"{h['emoji']} {h['status']}</span><br>"
                        f"<small style='color:#888'>"
                        f"Cong: {h['avg_cong']}% | "
                        f"TTI: {h['avg_tti']} | "
                        f"Anomalies: {h['anomalies']}"
                        f"</small></div>",
                        unsafe_allow_html=True,
                    )

            st.divider()

            # ── HEALTH SCORE BAR CHART ───────────────
            st.markdown("#### Traffic Health Score Ranking")
            fig_ths = go.Figure(go.Bar(
                x            = list(health_data.keys()),
                y            = [h["score"] for h in health_data.values()],
                marker_color = [h["color"] for h in health_data.values()],
                text         = [
                    f"{h['score']} ({h['grade']})"
                    for h in health_data.values()
                ],
                textposition = "outside",
            ))
            fig_ths.add_hline(
                y               = 65,
                line_dash       = "dash",
                line_color      = "#FFD700",
                annotation_text = "Acceptable threshold",
            )
            fig_ths.update_layout(
                title        = "City Traffic Health Score (THS) — Higher = Better",
                yaxis_title  = "Health Score (0–100)",
                yaxis_range  = [0, 115],
                paper_bgcolor= "#0e1117",
                plot_bgcolor = "#0e1117",
                font_color   = "#aaa",
                xaxis_tickangle = -30,
            )
            st.plotly_chart(fig_ths, use_container_width=True)

            st.divider()

            # ── SUB-SCORE HEATMAP ────────────────────
            st.markdown("#### Sub-Score Heatmap")
            st.caption(
                "Each cell shows the health sub-score (0–100) "
                "for that city-dimension combination. "
                "Green = healthy, Red = needs attention."
            )

            sub_dims   = [
                "Congestion Health", "Speed Health",
                "Incident Health",   "Anomaly Health",
                "TTI Health",
            ]
            city_names_h = list(health_data.keys())
            z_matrix     = [
                [health_data[c]["sub_scores"].get(d, 0)
                 for c in city_names_h]
                for d in sub_dims
            ]

            fig_heat = go.Figure(go.Heatmap(
                z            = z_matrix,
                x            = city_names_h,
                y            = sub_dims,
                colorscale   = [
                    [0.0,  "#FF4B4B"],
                    [0.35, "#FF8C00"],
                    [0.65, "#FFD700"],
                    [1.0,  "#00FFAA"],
                ],
                zmin         = 0,
                zmax         = 100,
                text         = [
                    [str(round(health_data[c]["sub_scores"].get(d, 0), 1))
                     for c in city_names_h]
                    for d in sub_dims
                ],
                texttemplate = "%{text}",
                textfont     = {"size": 11},
                hoverongaps  = False,
            ))
            fig_heat.update_layout(
                paper_bgcolor = "#0e1117",
                plot_bgcolor  = "#0e1117",
                font_color    = "#aaa",
                height        = 320,
                xaxis_tickangle = -30,
            )
            st.plotly_chart(fig_heat, use_container_width=True)

            st.divider()

            # ── STATUS DISTRIBUTION ──────────────────
            st.markdown("#### Status Distribution")
            sc_left, sc_right = st.columns(2)

            with sc_left:
                status_labels = list(
                    nat_summary["status_counts"].keys()
                )
                status_vals   = list(
                    nat_summary["status_counts"].values()
                )
                status_colors = {
                    "Healthy":  "#00FFAA",
                    "Good":     "#7CFC00",
                    "Fair":     "#FFD700",
                    "Poor":     "#FF8C00",
                    "Critical": "#FF4B4B",
                }
                fig_pie = go.Figure(go.Pie(
                    labels    = status_labels,
                    values    = status_vals,
                    hole      = 0.5,
                    marker    = dict(colors=[
                        status_colors.get(s, "#aaa")
                        for s in status_labels
                    ]),
                    textinfo  = "label+percent+value",
                ))
                fig_pie.update_layout(
                    title        = "Cities by Health Status",
                    paper_bgcolor= "#0e1117",
                    font_color   = "#aaa",
                    legend       = dict(bgcolor="#0e1117"),
                    height       = 320,
                )
                st.plotly_chart(fig_pie, use_container_width=True)

            with sc_right:
                # National avg gauge
                nat_color = (
                    "#00FFAA" if nat_summary["national_avg"] >= 65
                    else "#FFD700" if nat_summary["national_avg"] >= 40
                    else "#FF4B4B"
                )
                fig_gauge = go.Figure(go.Indicator(
                    mode  = "gauge+number+delta",
                    value = nat_summary["national_avg"],
                    title = {"text": "National Avg THS"},
                    delta = {"reference": 65},
                    gauge = {
                        "axis": {"range": [0, 100]},
                        "bar":  {"color": nat_color},
                        "steps": [
                            {"range": [0,  35], "color": "#3a1a1a"},
                            {"range": [35, 65], "color": "#3a3a1a"},
                            {"range": [65, 100],"color": "#1a3a1a"},
                        ],
                        "threshold": {
                            "line":      {"color": "#FFD700", "width": 3},
                            "thickness": 0.75,
                            "value":     65,
                        },
                    },
                ))
                fig_gauge.update_layout(
                    paper_bgcolor= "#0e1117",
                    font_color   = "#aaa",
                    height       = 320,
                )
                st.plotly_chart(fig_gauge, use_container_width=True)

            st.divider()

            # ── EXPORT ───────────────────────────────
            health_rows = []
            for city, h in health_data.items():
                health_rows.append({
                    "City":               city,
                    "THS Score":          h["score"],
                    "Grade":              h["grade"],
                    "Status":             h["status"],
                    "Avg Congestion %":   h["avg_cong"],
                    "Avg TTI":            h["avg_tti"],
                    "Anomalies":          h["anomalies"],
                    "Congestion Health":
                        h["sub_scores"]["Congestion Health"],
                    "Speed Health":
                        h["sub_scores"]["Speed Health"],
                    "Incident Health":
                        h["sub_scores"]["Incident Health"],
                    "Anomaly Health":
                        h["sub_scores"]["Anomaly Health"],
                    "TTI Health":
                        h["sub_scores"]["TTI Health"],
                })

            df_health = pd.DataFrame(health_rows)
            st.dataframe(df_health, use_container_width=True)

            csv_health = df_health.to_csv(index=False).encode()
            st.download_button(
                "⬇️ Export City Health Data (CSV)",
                csv_health,
                file_name=(
                    f"city_health_"
                    f"{datetime.now().strftime('%Y%m%d_%H%M')}.csv"
                ),
                mime="text/csv",
            )
    # ════════════════════════════════════════
    # TAB 10 — METHODOLOGY EXPLAINER
    # ════════════════════════════════════════
    with tabs[9]:
        st.markdown(
            '<p class="section-header">'
            '📖 System Methodology & Architecture</p>',
            unsafe_allow_html=True,
        )
        st.caption(
            "A complete self-documentation of the TrafficAI system — "
            "data sources, ML pipeline, original metrics, and "
            "algorithms. Reference this tab directly in your paper."
        )

        # ── SYSTEM ARCHITECTURE ──────────────────
        st.markdown("### 🏗️ System Architecture Overview")
        st.markdown(
            """
<div class="metric-card">
<b style="color:#00FFAA">TrafficAI — Three-Layer Architecture</b><br><br>
<b style="color:#1c7ed6">Layer 1 — Data Collection</b><br>
TomTom Traffic API v4 (flow) + v5 (incidents) →
5 road segments per city × 79 cities →
Real-time speed, free-flow speed, confidence, incidents<br><br>
<b style="color:#FFD700">Layer 2 — Intelligence Pipeline</b><br>
RandomForest Classifier → Congestion Class (Low/Moderate/High)<br>
XGBoost Regressor → Travel Time Index (TTI)<br>
IsolationForest → Anomaly Detection<br>
Rule-based Optimizer → Signal Timing<br>
Monte Carlo Engine → Probabilistic Forecast<br><br>
<b style="color:#00FFAA">Layer 3 — Output & Visualisation</b><br>
Live Folium Map · City Analytics · ML Insights ·
Signal Control · Incident Monitor · 6-Hour Forecast ·
Route Optimizer · Data Explorer · City Health Dashboard
</div>
            """,
            unsafe_allow_html=True,
        )

        st.divider()

        # ── DATA PIPELINE ────────────────────────
        st.markdown("### 📡 Data Collection Pipeline")

        col1, col2 = st.columns(2)
        with col1:
            st.markdown(
                """
<div class="metric-card">
<b style="color:#00FFAA">TomTom Flow API (v4)</b><br><br>
Endpoint: <code>/flowSegmentData/absolute/10/json</code><br>
Fields returned:<br>
- currentSpeed (km/h)<br>
- freeFlowSpeed (km/h)<br>
- confidence (0.0–1.0)<br>
- roadClosure (bool)<br><br>
Query method: Point-based (lat, lon)<br>
Unit: KMPH<br>
Retry policy: 3 attempts, exponential backoff<br>
Rate limiting: 0.2s delay between segment calls
</div>
                """,
                unsafe_allow_html=True,
            )

        with col2:
            st.markdown(
                """
<div class="metric-card">
<b style="color:#00FFAA">TomTom Incidents API (v5)</b><br><br>
Endpoint: <code>/incidentDetails</code><br>
Fields returned:<br>
- type, geometry (coordinates)<br>
- iconCategory (incident category)<br>
- magnitudeOfDelay (0–4)<br>
- events (description, code)<br><br>
Query method: Bounding box (±0.3°)<br>
Coverage: ~33km radius per city<br>
Filter: timeValidityFilter=present<br>
Language: en-GB
</div>
                """,
                unsafe_allow_html=True,
            )

        st.divider()

        # ── ML PIPELINE ──────────────────────────
        st.markdown("### 🤖 Machine Learning Pipeline")

        m1, m2, m3 = st.columns(3)
        with m1:
            st.markdown(
                """
<div class="metric-card">
<b style="color:#00FFAA">Model 1</b><br>
RandomForest Classifier<br><br>
<b>Task:</b> Congestion classification<br>
<b>Output:</b> Low / Moderate / High<br>
<b>Trees:</b> 200<br>
<b>Max depth:</b> 10<br>
<b>Class weight:</b> Balanced<br>
<b>Features:</b> 9<br>
<b>Training samples:</b> 2,000<br>
<b>Test split:</b> 20%
</div>
                """,
                unsafe_allow_html=True,
            )

        with m2:
            st.markdown(
                """
<div class="metric-card">
<b style="color:#FFD700">Model 2</b><br>
XGBoost Regressor<br><br>
<b>Task:</b> TTI prediction<br>
<b>Output:</b> Travel Time Index<br>
<b>Trees:</b> 300<br>
<b>Max depth:</b> 6<br>
<b>Learning rate:</b> 0.05<br>
<b>Subsample:</b> 0.8<br>
<b>ColSample:</b> 0.8<br>
<b>Loss:</b> RMSE
</div>
                """,
                unsafe_allow_html=True,
            )

        with m3:
            st.markdown(
                """
<div class="metric-card">
<b style="color:#FF4B4B">Model 3</b><br>
Isolation Forest<br><br>
<b>Task:</b> Anomaly detection<br>
<b>Output:</b> Normal / Anomaly<br>
<b>Trees:</b> 200<br>
<b>Contamination:</b> 5%<br>
<b>Method:</b> Random partitioning<br>
<b>Score:</b> Decision function<br>
<b>Use case:</b> Sensor errors,<br>
unusual traffic events
</div>
                """,
                unsafe_allow_html=True,
            )

        st.divider()

        # ── FEATURE ENGINEERING ──────────────────
        st.markdown("### ⚙️ Feature Engineering")
        st.markdown(
            """
| Feature | Description | Range |
|---------|-------------|-------|
| `hour` | Hour of day | 0–23 |
| `day_of_week` | Day (0=Mon, 6=Sun) | 0–6 |
| `city_id` | Encoded city identifier | 0–78 |
| `current_speed` | Real-time speed from TomTom | 0–200 km/h |
| `free_flow_speed` | Speed under no congestion | 0–200 km/h |
| `confidence` | API data confidence | 0.0–1.0 |
| `incident_count` | Active incidents in city | 0–N |
| `congestion_pct` | (1 - speed/ffs) × 100 | 0–100% |
| `congestion_ratio` | current_speed / free_flow_speed | 0–1.0 |
"""
        )

        st.divider()

        # ── ORIGINAL METRICS ─────────────────────
        st.markdown("### 📐 Original Metrics Defined in This Research")

        om1, om2 = st.columns(2)
        with om1:
            st.markdown(
                """
<div class="metric-card">
<b style="color:#00FFAA">
City Traffic Resilience Score (CTRS)
</b><br><br>
A weighted composite of four sub-indices:<br><br>
- Recovery Speed (35%) —
  mean(current/freeflow speed ratio) × 100<br>
- Network Redundancy (25%) —
  segment availability minus closure/incident penalties<br>
- Incident Absorption (25%) —
  network headroom minus incident severity penalties<br>
- Signal Adaptability (15%) —
  alignment between green duration and congestion demand<br><br>
<b>Range:</b> 0–100 | <b>Grade:</b> A–F<br>
<b>Higher = more resilient network</b>
</div>
            """,
                unsafe_allow_html=True,
            )

        with om2:
            st.markdown(
                """
<div class="metric-card">
<b style="color:#FFD700">
Traffic Health Score (THS)
</b><br><br>
Inverse risk composite across five dimensions:<br><br>
- Congestion Health (30%) —
  100 - avg_congestion_pct<br>
- Speed Health (25%) —
  avg_speed_ratio × 100<br>
- Incident Health (20%) —
  100 - incident_severity_penalty<br>
- Anomaly Health (10%) —
  100 - anomaly_count × 20<br>
- TTI Health (15%) —
  100 - ((TTI-1)/2) × 100<br><br>
<b>Range:</b> 0–100 | <b>Grade:</b> A–F<br>
<b>Higher = healthier traffic conditions</b>
</div>
            """,
                unsafe_allow_html=True,
            )

        st.divider()

        om3, om4 = st.columns(2)
        with om3:
            st.markdown(
                """
<div class="metric-card">
<b style="color:#a78bfa">
Congestion Spread Risk %
</b><br><br>
Measures the proportion of road segments
that worsen due to congestion propagation
from high-congestion source segments.<br><br>
Formula:<br>
(segments_worsened / total_segments) × 100<br><br>
Propagation model:<br>
- Threshold: 55% congestion triggers spread<br>
- Decay: 35% reduction per network hop<br>
- Recovery: 8% natural clearance per time step<br>
- Time step: 15 minutes<br><br>
<b>Higher = greater network-wide risk</b>
</div>
            """,
                unsafe_allow_html=True,
            )

        with om4:
            st.markdown(
                """
<div class="metric-card">
<b style="color:#FF8C00">
Congestion Emission Index (CEI)
</b><br><br>
Ratio of actual emissions to theoretical
free-flow emissions for a road segment.<br><br>
Formula:<br>
CEI = (actual_CO₂ / freeflow_CO₂) × 100<br><br>
Emission model:<br>
- Base rate: 120g CO₂/km at optimal speed<br>
- Optimal speed: 60 km/h<br>
- Speed penalty: parabolic curve<br>
- Stop-go penalty: +4% per 10% cong above 40%<br>
- Vehicle mix factor: 1.08 (Indian urban fleet)<br><br>
<b>100 = free-flow baseline. Higher = worse.</b>
</div>
            """,
                unsafe_allow_html=True,
            )

        st.divider()

        # ── ALGORITHMS ───────────────────────────
        st.markdown("### 🔬 Algorithm Specifications")

        st.markdown("#### Congestion-Weighted Dijkstra")
        st.markdown(
            """
Standard Dijkstra shortest-path algorithm modified with
a congestion multiplier on each edge weight:
```
edge_cost = distance_km × (1 + congestion_pct / 100)
```

A road at 80% congestion costs 1.8× its physical distance,
naturally routing traffic away from congested segments.
Comparison against distance-only Dijkstra quantifies
the travel time saving of the congestion-aware route.
"""
        )

        st.markdown("#### Monte Carlo Forecast")
        st.markdown(
            """
Uncertainty quantification via input perturbation sampling:
```
for i in range(N=100):
    speed_i    = speed    + Normal(0, speed × 0.08 × horizon_factor)
    conf_i     = conf     + Normal(0, 0.05 × horizon_factor)
    incident_i = incident + Poisson(1) if random() < 0.15 else 0
    predict(speed_i, conf_i, incident_i) → TTI_i, cong_i
CI_lower = percentile(predictions, 10)
CI_upper = percentile(predictions, 90)
```

Horizon factor grows from 1.0 at T+0 to 2.2 at T+90min,
widening bands appropriately with forecast uncertainty.
"""
        )

        st.markdown("#### Signal Timing Optimiser")
        st.markdown(
            """
Rule-based heuristic with three congestion tiers:
```
if   congestion > 70%: green += 20s  (heavy — extended phase)
elif congestion > 40%: green += 10s  (moderate — slight extension)
else:                  green += 0s   (light — standard cycle)
if peak_hour:          green += 5s   (peak buffer)
if incident_count > 2: green -= 10s  (emergency clearance)
green = clip(green, min=15s, max=75s)
red   = 90 - green
```
"""
        )

        st.divider()

        # ── LIMITATIONS ──────────────────────────
        st.markdown("### ⚠️ Limitations & Future Work")
        st.markdown(
            """
<div class="metric-card">
<b style="color:#FFD700">Current Limitations</b><br><br>
- <b>Synthetic training data</b> — ML models trained on
  2,000 synthetic samples. Accuracy improves as real
  historical data accumulates via the CSV logger.<br>
- <b>5 segments per city</b> — Road network coverage is
  limited to key monitored segments, not the full city network.<br>
- <b>Simulated signals</b> — Signal state data is simulated;
  real ATMS integration would improve accuracy.<br>
- <b>Single API source</b> — TomTom only; multi-source
  fusion would improve data reliability.<br>
- <b>Static road graph</b> — Propagation and routing use
  a fixed topology; dynamic graph updates would be more accurate.
</div>
<br>
<div class="metric-card">
<b style="color:#00FFAA">Future Work</b><br><br>
- Integration with city ATMS for real signal data<br>
- LSTM-based forecasting once sufficient historical
  data is collected via the CSV logger<br>
- Multi-source data fusion (HERE Maps + Ola Maps)<br>
- Reinforcement learning for adaptive signal control<br>
- Expansion to full city road graph via OpenStreetMap<br>
- Mobile app interface for real-time commuter alerts
</div>
            """,
            unsafe_allow_html=True,
        )

        st.divider()

        # ── CITATION BLOCK ───────────────────────
        st.markdown("### 📝 Suggested Paper Citations")
        st.code(
            f"""System: TrafficAI — Real-Time Multi-City Traffic
Intelligence System with ML-Based Congestion Prediction
and Signal Optimisation

Data: TomTom Traffic API
  Flow:      api.tomtom.com/traffic/services/4/flowSegmentData
  Incidents: api.tomtom.com/traffic/services/5/incidentDetails

Models:
  Classifier:  RandomForestClassifier (sklearn 1.x)
  Regressor:   XGBRegressor (xgboost 2.x)
  Anomaly:     IsolationForest (sklearn 1.x)

Original Metrics:
  CTRS: City Traffic Resilience Score
  THS:  Traffic Health Score
  CEI:  Congestion Emission Index
  CSR:  Congestion Spread Risk

Generated: {datetime.now().strftime('%d %B %Y')}
""",
            language="text",
        )
# ─────────────────────────────────────────
# IDLE STATE
# ─────────────────────────────────────────
else:
    st.info(
        "🚦 System ready. Select cities in the sidebar "
        "and click **Fetch Live Traffic Data** to begin."
    )

    # Show methodology tab even before data fetch
    st.divider()
    method_tabs = st.tabs(["📖 Methodology"])
    with method_tabs[0]:
        st.markdown(
            '<p class="section-header">'
            '📖 System Methodology & Architecture</p>',
            unsafe_allow_html=True,
        )
        st.info(
            "Fetch traffic data first to unlock all tabs. "
            "The full methodology is available in the "
            "📖 Methodology tab after fetching."
        )
    # Preview map
    import folium
    preview = folium.Map(location=[20.5937, 78.9629],
                         zoom_start=5, tiles="CartoDB dark_matter")
    for city, (lat, lon) in CITIES.items():
        folium.Marker(
            [lat, lon],
            tooltip=city,
            icon=folium.Icon(color="blue", icon="info-sign"),
        ).add_to(preview)
    st_folium(preview, width=None, height=480, returned_objects=[])