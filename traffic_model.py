# traffic_model.py
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor, IsolationForest
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_absolute_error, r2_score, classification_report
from xgboost import XGBRegressor
import joblib
import os
from datetime import datetime

# ─────────────────────────────────────────
# 1.  SYNTHETIC TRAINING DATA  (realistic)
# ─────────────────────────────────────────
def generate_training_data(n_samples: int = 2000) -> pd.DataFrame:
    """
    Generates realistic synthetic traffic data that mirrors
    real-world Indian city patterns (peak hours, night lulls,
    weekend differences, city-specific free-flow speeds).
    """
    np.random.seed(42)

    hours        = np.random.randint(0, 24, n_samples)
    day_of_week  = np.random.randint(0, 7,  n_samples)   # 0=Mon … 6=Sun
    city_ids     = np.random.randint(0, 4,  n_samples)   # 0=Del 1=Mum 2=Ben 3=Hyd

    # City free-flow speeds (km/h) — based on real road limits
    city_ffs = {0: 60, 1: 55, 2: 50, 3: 60}
    free_flow_speeds = np.array([city_ffs[c] for c in city_ids], dtype=float)

    # Peak-hour congestion multipliers
    def congestion_factor(h, dow):
        is_weekend   = (dow >= 5)
        morning_peak = (h >= 8)  & (h <= 10) & ~is_weekend
        evening_peak = (h >= 17) & (h <= 20) & ~is_weekend
        weekend_peak = (h >= 11) & (h <= 14) &  is_weekend
        night        = (h >= 23) | (h <= 5)
        factor = np.where(morning_peak, 0.45,
                 np.where(evening_peak, 0.40,
                 np.where(weekend_peak, 0.65,
                 np.where(is_weekend,   0.85,
                 np.where(night,        0.90, 0.70)))))
        return factor

    factors       = congestion_factor(hours, day_of_week)
    noise         = np.random.normal(0, 0.06, n_samples)
    speed_ratios  = np.clip(factors + noise, 0.15, 1.0)
    current_speeds = np.round(free_flow_speeds * speed_ratios, 1)

    # Confidence: lower during peak & night
    base_conf  = np.where((hours >= 8) & (hours <= 20), 0.82, 0.70)
    confidence = np.clip(base_conf + np.random.normal(0, 0.05, n_samples), 0.4, 1.0)

    # Incident counts: Poisson-distributed, higher during peak
    incident_lambda = np.where((hours >= 8) & (hours <= 10), 3,
                      np.where((hours >= 17) & (hours <= 20), 4, 1))
    incident_counts = np.random.poisson(incident_lambda)

    # Derived features
    congestion_pct   = np.round((1 - speed_ratios) * 100, 2)
    congestion_ratio = np.round(speed_ratios, 3)

    # --- Target 1: congestion CLASS  (0=Low, 1=Moderate, 2=High) ---
    congestion_class = np.where(congestion_pct < 33, 0,
                       np.where(congestion_pct < 66, 1, 2))

    # --- Target 2: travel time index (TTI) ---
    # TTI = free_flow_time / actual_time = 1 / speed_ratio
    tti = np.round(1.0 / np.clip(speed_ratios, 0.15, 1.0), 3)

    df = pd.DataFrame({
        "hour":             hours,
        "day_of_week":      day_of_week,
        "city_id":          city_ids,
        "current_speed":    current_speeds,
        "free_flow_speed":  free_flow_speeds,
        "confidence":       np.round(confidence, 3),
        "incident_count":   incident_counts,
        "congestion_pct":   congestion_pct,
        "congestion_ratio": congestion_ratio,
        "congestion_class": congestion_class,
        "tti":              tti,
    })
    return df


# ─────────────────────────────────────────
# 2.  FEATURE LIST  (shared by all models)
# ─────────────────────────────────────────
FEATURES = [
    "hour",
    "day_of_week",
    "city_id",
    "current_speed",
    "free_flow_speed",
    "confidence",
    "incident_count",
    "congestion_pct",
    "congestion_ratio",
]

CITY_MAP = {city: idx for idx, city in enumerate([
    "Delhi", "Mumbai", "Bengaluru", "Hyderabad", "Chennai",
    "Kolkata", "Pune", "Ahmedabad", "Lucknow", "Jaipur",
    "Bhopal", "Patna", "Raipur", "Ranchi", "Bhubaneswar",
    "Guwahati", "Thiruvananthapuram", "Panaji", "Shimla",
    "Dehradun", "Chandigarh", "Imphal", "Shillong", "Aizawl",
    "Kohima", "Itanagar", "Agartala", "Gangtok", "Dispur",
    "Port Blair", "Silvassa", "Daman", "Kavaratti", "Puducherry",
    "Leh", "Srinagar", "Visakhapatnam", "Vijayawada", "Tirupati",
    "Warangal", "Coimbatore", "Madurai", "Salem", "Tiruchirappalli",
    "Mysuru", "Mangaluru", "Hubballi", "Nagpur", "Nashik",
    "Aurangabad", "Solapur", "Surat", "Vadodara", "Rajkot",
    "Jodhpur", "Udaipur", "Kota", "Kanpur", "Agra",
    "Varanasi", "Prayagraj", "Meerut", "Asansol", "Siliguri",
    "Indore", "Jabalpur", "Gwalior", "Ludhiana", "Amritsar",
    "Faridabad", "Gurugram", "Gaya", "Dhanbad", "Cuttack",
    "Rourkela", "Kochi", "Kozhikode", "Thrissur",
])}

# ─────────────────────────────────────────
# 3.  TRAIN ALL MODELS
# ─────────────────────────────────────────
def train_all_models(save_dir: str = "models"):
    """
    Trains and saves:
      • RandomForest  → congestion classifier  (0/1/2)
      • XGBoost       → TTI regressor
      • IsolationForest → anomaly / incident detector
    Returns a dict of fitted model objects.
    """
    os.makedirs(save_dir, exist_ok=True)
    df = generate_training_data(2000)

    X = df[FEATURES]
    y_class = df["congestion_class"]
    y_tti   = df["tti"]

    X_train, X_test, yc_train, yc_test, yt_train, yt_test = train_test_split(
        X, y_class, y_tti, test_size=0.2, random_state=42
    )

    # --- Scaler ---
    scaler = StandardScaler()
    X_train_sc = scaler.fit_transform(X_train)
    X_test_sc  = scaler.transform(X_test)

    # --- Classifier ---
    clf = RandomForestClassifier(
        n_estimators=200,
        max_depth=10,
        min_samples_leaf=5,
        class_weight="balanced",
        random_state=42,
        n_jobs=-1,
    )
    clf.fit(X_train_sc, yc_train)
    clf_report = classification_report(yc_test, clf.predict(X_test_sc),
                                       target_names=["Low","Moderate","High"],
                                       output_dict=True)

    # --- XGBoost TTI Regressor ---
    reg = XGBRegressor(
        n_estimators=300,
        max_depth=6,
        learning_rate=0.05,
        subsample=0.8,
        colsample_bytree=0.8,
        random_state=42,
        verbosity=0,
    )
    reg.fit(X_train_sc, yt_train,
            eval_set=[(X_test_sc, yt_test)],
            verbose=False)
    tti_mae = mean_absolute_error(yt_test, reg.predict(X_test_sc))
    tti_r2  = r2_score(yt_test, reg.predict(X_test_sc))

    # --- Isolation Forest (anomaly detection) ---
    iso = IsolationForest(
        n_estimators=200,
        contamination=0.05,   # expect ~5% anomalous readings
        random_state=42,
    )
    iso.fit(X_train_sc)

    # --- Persist ---
    joblib.dump(clf,    os.path.join(save_dir, "classifier.pkl"))
    joblib.dump(reg,    os.path.join(save_dir, "regressor.pkl"))
    joblib.dump(iso,    os.path.join(save_dir, "anomaly.pkl"))
    joblib.dump(scaler, os.path.join(save_dir, "scaler.pkl"))

    metrics = {
        "classifier": clf_report,
        "regressor":  {"MAE": round(tti_mae, 4), "R2": round(tti_r2, 4)},
    }

    return {
        "classifier": clf,
        "regressor":  reg,
        "anomaly":    iso,
        "scaler":     scaler,
        "metrics":    metrics,
    }


def load_or_train(save_dir: str = "models") -> dict:
    """Load persisted models if they exist, else train fresh."""
    paths = {
        "classifier": os.path.join(save_dir, "classifier.pkl"),
        "regressor":  os.path.join(save_dir, "regressor.pkl"),
        "anomaly":    os.path.join(save_dir, "anomaly.pkl"),
        "scaler":     os.path.join(save_dir, "scaler.pkl"),
    }
    if all(os.path.exists(p) for p in paths.values()):
        return {k: joblib.load(v) for k, v in paths.items()}
    return train_all_models(save_dir)


# ─────────────────────────────────────────
# 4.  INFERENCE HELPERS
# ─────────────────────────────────────────
def build_feature_row(
    city: str,
    current_speed: float,
    free_flow_speed: float,
    confidence: float,
    incident_count: int = 0,
    hour: int = None,
    day_of_week: int = None,
) -> np.ndarray:
    """Assembles a single feature row for inference."""
    now = datetime.now()
    h   = hour        if hour        is not None else now.hour
    dow = day_of_week if day_of_week is not None else now.weekday()
    cid = CITY_MAP.get(city, 0)

    congestion_ratio = current_speed / free_flow_speed if free_flow_speed > 0 else 0
    congestion_pct   = round((1 - congestion_ratio) * 100, 2)

    return np.array([[h, dow, cid, current_speed, free_flow_speed,
                      confidence, incident_count, congestion_pct, congestion_ratio]])


def predict_all(
    models: dict,
    city: str,
    current_speed: float,
    free_flow_speed: float,
    confidence: float,
    incident_count: int = 0,
) -> dict:
    """
    Run all three models and return a unified prediction dict.

    Returns
    -------
    {
        "congestion_class":  int   (0=Low, 1=Moderate, 2=High),
        "class_label":       str,
        "class_proba":       list[float],   # [P_low, P_mod, P_high]
        "tti":               float,         # travel time index
        "predicted_speed":   float,         # km/h
        "is_anomaly":        bool,
        "anomaly_score":     float,         # lower = more anomalous
    }
    """
    row    = build_feature_row(city, current_speed, free_flow_speed,
                               confidence, incident_count)
    row_sc = models["scaler"].transform(row)

    # Classifier
    cls       = int(models["classifier"].predict(row_sc)[0])
    cls_proba = models["classifier"].predict_proba(row_sc)[0].tolist()
    labels    = ["Low", "Moderate", "High"]

    # Regressor → TTI → predicted speed
    tti             = float(models["regressor"].predict(row_sc)[0])
    predicted_speed = round(free_flow_speed / max(tti, 0.1), 1)

    # Anomaly
    score      = float(models["anomaly"].decision_function(row_sc)[0])
    is_anomaly = bool(models["anomaly"].predict(row_sc)[0] == -1)

    return {
        "congestion_class": cls,
        "class_label":      labels[cls],
        "class_proba":      [round(p, 3) for p in cls_proba],
        "tti":              round(tti, 3),
        "predicted_speed":  predicted_speed,
        "is_anomaly":       is_anomaly,
        "anomaly_score":    round(score, 4),
    }


# ─────────────────────────────────────────
# 5.  SIGNAL OPTIMIZER  (heuristic + stub)
# ─────────────────────────────────────────
def optimize_signal_timing(
    congestion_pct: float,
    incident_count: int,
    current_green: int = 30,
    is_peak: bool = False,
) -> dict:
    """
    Rule-based signal timing optimizer.
    Returns recommended green/red durations and a justification string.
    """
    base = current_green

    # Increase green time proportionally to congestion
    if congestion_pct > 70:
        adjustment = +20
        reason = "Heavy congestion — extended green phase"
    elif congestion_pct > 40:
        adjustment = +10
        reason = "Moderate congestion — slight green extension"
    else:
        adjustment = 0
        reason = "Light traffic — standard cycle maintained"

    # Extra buffer during peak hours
    if is_peak:
        adjustment += 5
        reason += " (peak hour buffer applied)"

    # Pull back if incident nearby — allow emergency vehicle flow
    if incident_count > 2:
        adjustment -= 10
        reason += " | Incident nearby — shortened cycle for clearance"

    new_green = int(np.clip(base + adjustment, 15, 75))
    new_red   = 90 - new_green

    return {
        "recommended_green": new_green,
        "recommended_red":   new_red,
        "adjustment":        adjustment,
        "reason":            reason,
    }