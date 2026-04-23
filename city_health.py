# city_health.py
"""
City Health Dashboard for TrafficAI
--------------------------------------
Computes an overall Traffic Health Score (THS)
for each city — a single 0-100 number summarising
the current state of traffic across all dimensions.

Health Score formula:
  THS = 100 - weighted_penalty

Penalties come from:
  - High congestion
  - Low speed ratio
  - Active incidents
  - Anomalies detected
  - Poor signal alignment
  - High TTI

This is the inverse of a risk score — higher = healthier.
"""


# ─────────────────────────────────────────
# WEIGHTS
# ─────────────────────────────────────────
THS_WEIGHTS = {
    "congestion":  0.30,
    "speed_ratio": 0.25,
    "incidents":   0.20,
    "anomalies":   0.10,
    "tti":         0.15,
}


def compute_health_score(
    predictions:      list,
    incident_summary: dict,
) -> dict:
    """
    Computes Traffic Health Score for a single city.

    Returns
    -------
    dict with score, grade, color, status, and sub-scores
    """
    if not predictions:
        return {
            "score":      0,
            "grade":      "N/A",
            "color":      "#555",
            "status":     "No Data",
            "sub_scores": {},
        }

    # ── SUB-SCORES (all 0–100, higher = healthier) ──
    avg_cong  = sum(p["congestion_pct"]  for p in predictions) / len(predictions)
    avg_ratio = sum(p["congestion_ratio"] for p in predictions) / len(predictions)
    avg_tti   = sum(p["tti"]             for p in predictions) / len(predictions)
    anomalies = sum(1 for p in predictions if p["is_anomaly"])

    # Congestion health (0 cong = 100, 100 cong = 0)
    cong_health  = round(max(0, 100 - avg_cong), 2)

    # Speed ratio health (ratio=1.0 = 100, ratio=0 = 0)
    speed_health = round(min(avg_ratio * 100, 100), 2)

    # Incident health
    critical = incident_summary.get("critical", 0)
    moderate = incident_summary.get("moderate", 0)
    minor    = incident_summary.get("minor",    0)
    inc_penalty = min(100, critical * 25 + moderate * 10 + minor * 3)
    inc_health  = round(max(0, 100 - inc_penalty), 2)

    # Anomaly health
    anom_penalty = min(100, anomalies * 20)
    anom_health  = round(max(0, 100 - anom_penalty), 2)

    # TTI health (TTI=1.0 = 100, TTI=3.0 = 0)
    tti_health = round(max(0, 100 - ((avg_tti - 1.0) / 2.0) * 100), 2)

    # Composite
    score = round(
        THS_WEIGHTS["congestion"]  * cong_health  +
        THS_WEIGHTS["speed_ratio"] * speed_health +
        THS_WEIGHTS["incidents"]   * inc_health   +
        THS_WEIGHTS["anomalies"]   * anom_health  +
        THS_WEIGHTS["tti"]         * tti_health,
        2
    )
    score = max(0, min(score, 100))

    # Grade and color
    if score >= 80:
        grade  = "A"
        color  = "#00FFAA"
        status = "Healthy"
        emoji  = "🟢"
    elif score >= 65:
        grade  = "B"
        color  = "#7CFC00"
        status = "Good"
        emoji  = "🟡"
    elif score >= 50:
        grade  = "C"
        color  = "#FFD700"
        status = "Fair"
        emoji  = "🟠"
    elif score >= 35:
        grade  = "D"
        color  = "#FF8C00"
        status = "Poor"
        emoji  = "🔴"
    else:
        grade  = "F"
        color  = "#FF4B4B"
        status = "Critical"
        emoji  = "🚨"

    return {
        "score":   score,
        "grade":   grade,
        "color":   color,
        "status":  status,
        "emoji":   emoji,
        "sub_scores": {
            "Congestion Health":  cong_health,
            "Speed Health":       speed_health,
            "Incident Health":    inc_health,
            "Anomaly Health":     anom_health,
            "TTI Health":         tti_health,
        },
        "avg_cong":   round(avg_cong,  1),
        "avg_ratio":  round(avg_ratio, 3),
        "avg_tti":    round(avg_tti,   3),
        "anomalies":  anomalies,
    }


def multi_city_health(
    ml_predictions: dict,
    incident_risk:  dict,
) -> dict:
    """
    Computes health scores for all cities.
    Returns dict keyed by city name, sorted by score descending.
    """
    results = {}
    for city, preds in ml_predictions.items():
        if not preds:
            continue
        inc_summary = (
            incident_risk.get(city, {}).get("summary", {})
        )
        results[city] = compute_health_score(preds, inc_summary)

    # Sort by score descending
    return dict(
        sorted(results.items(),
               key=lambda x: x[1]["score"],
               reverse=True)
    )


def national_health_summary(health_data: dict) -> dict:
    """
    Computes a national-level traffic health overview.
    """
    if not health_data:
        return {}

    scores   = [v["score"] for v in health_data.values()]
    statuses = [v["status"] for v in health_data.values()]

    national_avg = round(sum(scores) / len(scores), 1)
    healthiest   = max(health_data.items(), key=lambda x: x[1]["score"])
    worst        = min(health_data.items(), key=lambda x: x[1]["score"])

    status_counts = {}
    for s in statuses:
        status_counts[s] = status_counts.get(s, 0) + 1

    return {
        "national_avg":   national_avg,
        "healthiest_city": healthiest[0],
        "healthiest_score": healthiest[1]["score"],
        "worst_city":     worst[0],
        "worst_score":    worst[1]["score"],
        "status_counts":  status_counts,
        "total_cities":   len(health_data),
    }