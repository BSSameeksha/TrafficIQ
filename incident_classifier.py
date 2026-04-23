# incident_classifier.py
"""
Incident Severity Classifier for TrafficAI
-------------------------------------------
Uses weighted keyword pattern matching to classify
traffic incidents into severity levels and predict
clearance times.

This is a rule-based NLP classifier — suitable for
research papers as a lightweight baseline model that
can be compared against ML-based classifiers in future work.
"""

import re
from datetime import datetime


# ─────────────────────────────────────────
# SEVERITY KEYWORD WEIGHTS
# ─────────────────────────────────────────
CRITICAL_KEYWORDS = {
    "accident":        10,
    "collision":       10,
    "crash":           10,
    "overturned":      12,
    "jackknifed":      12,
    "fire":            15,
    "explosion":       15,
    "fatality":        15,
    "fatal":           15,
    "multi-vehicle":   12,
    "pileup":          12,
    "pile-up":         12,
    "road closed":     10,
    "closure":          8,
    "blocked":          8,
    "flooding":        10,
    "landslide":       12,
    "bridge":           8,
    "emergency":        9,
    "hazmat":          15,
    "spillage":         9,
}

MODERATE_KEYWORDS = {
    "breakdown":        5,
    "stalled":          5,
    "disabled vehicle": 5,
    "debris":           6,
    "obstruction":      5,
    "roadwork":         4,
    "construction":     4,
    "lane closed":      6,
    "reduced lanes":    5,
    "slow":             3,
    "congestion":       3,
    "delay":            3,
    "diversion":        5,
    "detour":           5,
    "pothole":          4,
    "surface":          3,
}

MINOR_KEYWORDS = {
    "caution":          2,
    "advisory":         2,
    "information":      1,
    "event":            2,
    "weather":          2,
    "fog":              3,
    "rain":             2,
    "wind":             2,
    "minor":            1,
    "slight":           1,
}

# Magnitude of delay mapping from TomTom API
DELAY_SEVERITY = {
    0: 0,    # unknown
    1: 2,    # minor
    2: 5,    # moderate
    3: 8,    # major
    4: 12,   # undefined (treat as critical)
}

# Clearance time estimates (minutes) per severity + type
CLEARANCE_TIMES = {
    "Critical": {
        "accident":    90,
        "fire":       120,
        "flooding":    60,
        "landslide":  180,
        "default":     75,
    },
    "Moderate": {
        "breakdown":   25,
        "roadwork":    45,
        "debris":      20,
        "default":     30,
    },
    "Minor": {
        "default":     10,
    },
}


# ─────────────────────────────────────────
# CLASSIFIER
# ─────────────────────────────────────────
def _score_text(text: str) -> tuple:
    """
    Scores incident description text against keyword banks.
    Returns (critical_score, moderate_score, minor_score)
    """
    text_lower = text.lower()
    c_score = sum(
        weight for kw, weight in CRITICAL_KEYWORDS.items()
        if kw in text_lower
    )
    m_score = sum(
        weight for kw, weight in MODERATE_KEYWORDS.items()
        if kw in text_lower
    )
    n_score = sum(
        weight for kw, weight in MINOR_KEYWORDS.items()
        if kw in text_lower
    )
    return c_score, m_score, n_score


def _detect_type(text: str) -> str:
    """Detects the primary incident type from description."""
    text_lower = str(text).lower() if text else ""
    type_patterns = {
        "accident":   ["accident", "collision", "crash", "pileup"],
        "fire":       ["fire", "explosion", "burning"],
        "flooding":   ["flood", "waterlogging", "submerged"],
        "landslide":  ["landslide", "rockfall", "mudslide"],
        "breakdown":  ["breakdown", "stalled", "disabled"],
        "roadwork":   ["roadwork", "construction", "repair"],
        "debris":     ["debris", "obstruction", "fallen"],
    }
    for inc_type, patterns in type_patterns.items():
        if any(p in text_lower for p in patterns):
            return inc_type
    return "default"


def classify_incident(
    description:       str,
    category:          str = "",
    magnitude_of_delay: int = 0,
) -> dict:
    """
    Classifies a single incident.

    Parameters
    ----------
    description        : str  — raw text from TomTom
    category           : str  — TomTom iconCategory
    magnitude_of_delay : int  — TomTom delay magnitude (0–4)

    Returns
    -------
    dict with severity, confidence, clearance_time, etc.
    """
    # Score the description
    c_score, m_score, n_score = _score_text(description)

    # Add delay magnitude score
    delay_score = DELAY_SEVERITY.get(magnitude_of_delay, 0)
    c_score    += delay_score * 0.6
    m_score    += delay_score * 0.3

    # Add category hints
    cat_lower = str(category).lower() if category is not None else ""
    if any(k in cat_lower for k in ["accident", "danger", "closed"]):
        c_score += 5
    elif any(k in cat_lower for k in ["roadwork", "jam", "slow"]):
        m_score += 3

    total = c_score + m_score + n_score + 1e-9

    # Determine severity
    if c_score >= 8 or (c_score / total) >= 0.5:
        severity   = "Critical"
        confidence = min(round(c_score / total, 2), 0.99)
        color      = "#FF4B4B"
        emoji      = "🔴"
    elif m_score >= 5 or (m_score / total) >= 0.4:
        severity   = "Moderate"
        confidence = min(round(m_score / total, 2), 0.99)
        color      = "#FFD700"
        emoji      = "🟡"
    else:
        severity   = "Minor"
        confidence = max(round(n_score / total, 2), 0.40)
        color      = "#00FFAA"
        emoji      = "🟢"

    # If no keywords matched at all — default to moderate
    if c_score == 0 and m_score == 0 and n_score == 0:
        severity   = "Moderate"
        confidence = 0.45
        color      = "#FFD700"
        emoji      = "🟡"

    # Detect incident type
    inc_type = _detect_type(description)

    # Estimate clearance time
    severity_times = CLEARANCE_TIMES.get(severity, {})
    clearance_min  = severity_times.get(
        inc_type,
        severity_times.get("default", 15)
    )

    # Adjust clearance for peak hours
    hour = datetime.now().hour
    is_peak = (8 <= hour <= 10) or (17 <= hour <= 20)
    if is_peak:
        clearance_min = int(clearance_min * 1.35)

    return {
        "severity":       severity,
        "confidence":     confidence,
        "color":          color,
        "emoji":          emoji,
        "incident_type":  inc_type,
        "clearance_min":  clearance_min,
        "c_score":        round(c_score, 2),
        "m_score":        round(m_score, 2),
        "n_score":        round(n_score, 2),
        "is_peak":        is_peak,
    }


def classify_city_incidents(incidents: list) -> list:
    """
    Classifies all incidents for a city.
    Returns enriched incident list with severity fields added.
    """
    classified = []
    for inc in incidents:
        desc     = str(inc.get("description", "Unknown incident") or "Unknown incident")
        category = str(inc.get("category",    "") or "")
        delay    = int(inc.get("delay",       0)  or 0)

        result = classify_incident(desc, category, delay)

        classified.append({
            **inc,
            "severity":      result["severity"],
            "confidence":    result["confidence"],
            "color":         result["color"],
            "emoji":         result["emoji"],
            "incident_type": result["incident_type"],
            "clearance_min": result["clearance_min"],
            "is_peak":       result["is_peak"],
        })

    # Sort by severity — Critical first
    order = {"Critical": 0, "Moderate": 1, "Minor": 2}
    classified.sort(key=lambda x: order.get(x["severity"], 3))
    return classified


def city_incident_summary(classified: list) -> dict:
    """
    Summarises classified incidents for a city.
    """
    if not classified:
        return {
            "total":          0,
            "critical":       0,
            "moderate":       0,
            "minor":          0,
            "risk_score":     0,
            "avg_clearance":  0,
            "risk_level":     "Low",
            "risk_color":     "#00FFAA",
        }

    counts = {"Critical": 0, "Moderate": 0, "Minor": 0}
    for inc in classified:
        counts[inc["severity"]] = counts.get(inc["severity"], 0) + 1

    # Risk score: weighted sum
    risk_score = round(
        min(100, (
            counts["Critical"] * 30 +
            counts["Moderate"] * 10 +
            counts["Minor"]    *  3
        )),
        1
    )

    avg_clearance = round(
        sum(i["clearance_min"] for i in classified) / len(classified), 1
    )

    if risk_score >= 60:
        risk_level = "High"
        risk_color = "#FF4B4B"
    elif risk_score >= 25:
        risk_level = "Moderate"
        risk_color = "#FFD700"
    else:
        risk_level = "Low"
        risk_color = "#00FFAA"

    return {
        "total":          len(classified),
        "critical":       counts["Critical"],
        "moderate":       counts["Moderate"],
        "minor":          counts["Minor"],
        "risk_score":     risk_score,
        "avg_clearance":  avg_clearance,
        "risk_level":     risk_level,
        "risk_color":     risk_color,
    }


def multi_city_incident_risk(
    city_incidents: dict,
) -> dict:
    """
    Runs classification + summary for all cities.
    Returns dict keyed by city.
    """
    results = {}
    for city, incidents in city_incidents.items():
        classified = classify_city_incidents(incidents)
        summary    = city_incident_summary(classified)
        results[city] = {
            "classified": classified,
            "summary":    summary,
        }
    return results