# data_logger.py
import os
import csv
import json
from datetime import datetime
import pandas as pd


# ─────────────────────────────────────────
# CONFIG
# ─────────────────────────────────────────
LOG_DIR      = "traffic_logs"
MAIN_LOG     = os.path.join(LOG_DIR, "traffic_history.csv")
SESSION_LOG  = os.path.join(LOG_DIR, "sessions.json")

FIELDNAMES = [
    "timestamp",
    "session_id",
    "city",
    "segment",
    "lat",
    "lon",
    "current_speed",
    "free_flow_speed",
    "congestion_pct",
    "congestion_ratio",
    "confidence",
    "road_closure",
    "incident_count",
    "congestion_class",
    "tti",
    "predicted_speed",
    "is_anomaly",
    "anomaly_score",
    "hour",
    "day_of_week",
    "is_peak",
]


# ─────────────────────────────────────────
# SETUP
# ─────────────────────────────────────────
def _ensure_log_dir():
    os.makedirs(LOG_DIR, exist_ok=True)
    if not os.path.exists(MAIN_LOG):
        with open(MAIN_LOG, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
            writer.writeheader()


def _generate_session_id() -> str:
    return datetime.now().strftime("SESSION_%Y%m%d_%H%M%S")


# ─────────────────────────────────────────
# CORE LOGGER
# ─────────────────────────────────────────
def log_session(
    ml_predictions: dict,
    city_incidents: dict,
    city_signals:   dict,
) -> str:
    """
    Logs all segment-level predictions from a fetch session
    to the master CSV file.

    Parameters
    ----------
    ml_predictions : dict  {city: [pred_dicts]}
    city_incidents : dict  {city: [incident_dicts]}
    city_signals   : dict  {city: [signal_dicts]}

    Returns
    -------
    session_id : str
    """
    _ensure_log_dir()
    session_id = _generate_session_id()
    now        = datetime.now()
    hour       = now.hour
    dow        = now.weekday()
    is_peak    = (8 <= hour <= 10) or (17 <= hour <= 20)

    rows = []
    for city, preds in ml_predictions.items():
        inc_count = len(city_incidents.get(city, []))
        for p in preds:
            rows.append({
                "timestamp":        now.strftime("%Y-%m-%d %H:%M:%S"),
                "session_id":       session_id,
                "city":             city,
                "segment":          p.get("label", ""),
                "lat":              p.get("lat", ""),
                "lon":              p.get("lon", ""),
                "current_speed":    p.get("current_speed", ""),
                "free_flow_speed":  p.get("free_flow_speed", ""),
                "congestion_pct":   p.get("congestion_pct", ""),
                "congestion_ratio": p.get("congestion_ratio", ""),
                "confidence":       p.get("confidence", ""),
                "road_closure":     p.get("road_closure", False),
                "incident_count":   inc_count,
                "congestion_class": p.get("congestion_class", ""),
                "tti":              p.get("tti", ""),
                "predicted_speed":  p.get("predicted_speed", ""),
                "is_anomaly":       p.get("is_anomaly", False),
                "anomaly_score":    p.get("anomaly_score", ""),
                "hour":             hour,
                "day_of_week":      dow,
                "is_peak":          is_peak,
            })

    with open(MAIN_LOG, "a", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
        writer.writerows(rows)

    # Save session metadata
    _log_session_meta(session_id, now, list(ml_predictions.keys()), len(rows))

    return session_id


def _log_session_meta(
    session_id: str,
    timestamp:  datetime,
    cities:     list,
    row_count:  int,
):
    sessions = []
    if os.path.exists(SESSION_LOG):
        with open(SESSION_LOG, "r") as f:
            try:
                sessions = json.load(f)
            except json.JSONDecodeError:
                sessions = []

    sessions.append({
        "session_id": session_id,
        "timestamp":  timestamp.strftime("%Y-%m-%d %H:%M:%S"),
        "cities":     cities,
        "rows_logged": row_count,
    })

    with open(SESSION_LOG, "w") as f:
        json.dump(sessions, f, indent=2)


# ─────────────────────────────────────────
# DATA RETRIEVAL
# ─────────────────────────────────────────
def load_history() -> pd.DataFrame:
    """Load full traffic history as DataFrame."""
    _ensure_log_dir()
    if not os.path.exists(MAIN_LOG):
        return pd.DataFrame(columns=FIELDNAMES)
    df = pd.read_csv(MAIN_LOG, parse_dates=["timestamp"])
    return df


def load_sessions() -> list:
    """Load session metadata list."""
    if not os.path.exists(SESSION_LOG):
        return []
    with open(SESSION_LOG, "r") as f:
        try:
            return json.load(f)
        except json.JSONDecodeError:
            return []


def get_city_history(city: str) -> pd.DataFrame:
    """Filter history for a specific city."""
    df = load_history()
    if df.empty:
        return df
    return df[df["city"] == city].copy()


def get_segment_history(city: str, segment: str) -> pd.DataFrame:
    """Filter history for a specific segment."""
    df = get_city_history(city)
    if df.empty:
        return df
    return df[df["segment"] == segment].copy()


def history_stats(df: pd.DataFrame) -> dict:
    """
    Compute summary statistics from historical data.
    """
    if df.empty:
        return {}

    numeric_cols = [
        "current_speed", "free_flow_speed",
        "congestion_pct", "tti", "confidence"
    ]

    stats = {}
    for col in numeric_cols:
        if col in df.columns:
            stats[col] = {
                "mean":   round(df[col].mean(), 2),
                "std":    round(df[col].std(),  2),
                "min":    round(df[col].min(),  2),
                "max":    round(df[col].max(),  2),
                "median": round(df[col].median(), 2),
            }

    stats["total_records"]  = len(df)
    stats["total_sessions"] = df["session_id"].nunique()
    stats["date_range"]     = {
        "from": str(df["timestamp"].min()),
        "to":   str(df["timestamp"].max()),
    }
    stats["anomaly_rate"] = round(
        df["is_anomaly"].astype(bool).mean() * 100, 2
    )
    stats["peak_avg_congestion"] = round(
        df[df["is_peak"] == True]["congestion_pct"].mean(), 2
    ) if "is_peak" in df.columns else None

    stats["offpeak_avg_congestion"] = round(
        df[df["is_peak"] == False]["congestion_pct"].mean(), 2
    ) if "is_peak" in df.columns else None

    return stats


def get_hourly_profile(city: str) -> pd.DataFrame:
    """
    Returns average congestion % per hour of day for a city.
    Useful for plotting the daily traffic pattern.
    """
    df = get_city_history(city)
    if df.empty:
        return pd.DataFrame(columns=["hour", "avg_congestion"])
    return (
        df.groupby("hour")["congestion_pct"]
        .mean()
        .round(2)
        .reset_index()
        .rename(columns={"congestion_pct": "avg_congestion"})
    )


def get_segment_trend(city: str, segment: str) -> pd.DataFrame:
    """
    Returns congestion % over time for a specific segment.
    """
    df = get_segment_history(city, segment)
    if df.empty:
        return pd.DataFrame(columns=["timestamp", "congestion_pct"])
    return df[["timestamp", "congestion_pct",
               "current_speed", "tti"]].sort_values("timestamp")


def export_for_retraining() -> pd.DataFrame:
    """
    Returns cleaned historical data formatted for
    retraining the ML models — same feature columns
    as generate_training_data() in traffic_model.py
    """
    df = load_history()
    if df.empty:
        return df

    required = [
        "hour", "day_of_week", "city",
        "current_speed", "free_flow_speed",
        "confidence", "incident_count",
        "congestion_pct", "congestion_ratio",
        "congestion_class", "tti",
    ]

    # Map city names to IDs
    city_list = df["city"].unique().tolist()
    city_id_map = {c: i for i, c in enumerate(sorted(city_list))}
    df["city_id"] = df["city"].map(city_id_map)

    available = [c for c in required if c in df.columns] + ["city_id"]
    clean     = df[available].dropna()
    return clean