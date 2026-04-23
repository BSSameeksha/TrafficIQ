# resilience_score.py
"""
City Traffic Resilience Score for TrafficAI
--------------------------------------------
Resilience = the ability of a road network to absorb
disruptions and return to normal operating conditions.

Four dimensions measured:
  1. Recovery Speed      — how fast congestion clears
  2. Network Redundancy  — availability of alternate paths
  3. Incident Absorption — how well the network handles incidents
  4. Signal Adaptability — how responsive signals are to demand

Each dimension scored 0–100, then weighted into a
composite Resilience Score.

This is an original metric defined for this research.
Paper citation template:
  "We define the City Traffic Resilience Score (CTRS) as a
   weighted composite of four sub-indices measuring recovery
   speed, network redundancy, incident absorption capacity,
   and signal adaptability across monitored road segments."
"""

import math


# ─────────────────────────────────────────
# DIMENSION WEIGHTS
# ─────────────────────────────────────────
WEIGHTS = {
    "recovery_speed":      0.35,
    "network_redundancy":  0.25,
    "incident_absorption": 0.25,
    "signal_adaptability": 0.15,
}

# Number of segments per city used to estimate redundancy
# More monitored segments = more route options = higher redundancy
REDUNDANCY_BASELINE = 5


# ─────────────────────────────────────────
# DIMENSION CALCULATORS
# ─────────────────────────────────────────
def _recovery_speed_score(predictions: list) -> float:
    """
    Measures how close current speeds are to free-flow speeds.
    Higher speed ratio → faster recovery potential.

    Score = mean(current_speed / free_flow_speed) * 100
    """
    if not predictions:
        return 0.0
    ratios = [
        min(p["current_speed"] / p["free_flow_speed"], 1.0)
        for p in predictions
        if p.get("free_flow_speed", 0) > 0
    ]
    if not ratios:
        return 0.0
    return round(sum(ratios) / len(ratios) * 100, 2)


def _network_redundancy_score(
    predictions:   list,
    incident_count: int,
) -> float:
    """
    Estimates network redundancy from:
    - Number of monitored segments (more = more alternate routes)
    - Proportion of non-congested segments (available capacity)
    - Absence of road closures

    Score penalised by road closures and high incident counts.
    """
    if not predictions:
        return 0.0

    n_segments    = len(predictions)
    clear_segs    = sum(
        1 for p in predictions if p["congestion_pct"] < 50
    )
    closure_count = sum(
        1 for p in predictions if p.get("road_closure", False)
    )

    # Base score from segment availability
    availability  = clear_segs / n_segments
    segment_bonus = min(n_segments / REDUNDANCY_BASELINE, 1.0)

    # Penalties
    closure_penalty  = closure_count * 15
    incident_penalty = min(incident_count * 5, 25)

    score = (
        availability * 70 +
        segment_bonus * 30 -
        closure_penalty -
        incident_penalty
    )
    return round(max(0.0, min(score, 100.0)), 2)


def _incident_absorption_score(
    incident_summary: dict,
    predictions:      list,
) -> float:
    """
    Measures how well the network absorbs active incidents.

    High absorption = few critical incidents relative to
    network size, low average congestion despite incidents.

    Score decreases with critical incidents and
    increases with network capacity headroom.
    """
    if not predictions:
        return 50.0

    critical  = incident_summary.get("critical", 0)
    moderate  = incident_summary.get("moderate", 0)
    total_inc = incident_summary.get("total",    0)

    # Network headroom — average free capacity
    avg_cong  = sum(
        p["congestion_pct"] for p in predictions
    ) / len(predictions)
    headroom  = max(0, 100 - avg_cong)

    # Incident penalty
    inc_penalty = (critical * 20) + (moderate * 8) + (total_inc * 2)

    score = headroom - inc_penalty
    return round(max(0.0, min(score, 100.0)), 2)


def _signal_adaptability_score(
    signals:     list,
    predictions: list,
) -> float:
    """
    Measures how well current signal timings match
    congestion demands across junctions.

    A well-adapted signal gives more green time to
    congested approaches. We measure alignment between
    congestion level and green duration.

    High alignment → high adaptability score.
    """
    if not signals or not predictions:
        return 50.0

    pred_lookup = {p["label"]: p["congestion_pct"] for p in predictions}
    alignments  = []

    for sig in signals:
        cong = pred_lookup.get(sig["junction"], 50)

        # Ideal green for this congestion level
        ideal_green = 15 + (cong / 100) * 60   # 15–75s range
        actual_green = sig.get("green_duration", 30)

        # Alignment = 1 - normalised deviation
        deviation   = abs(actual_green - ideal_green) / 60
        alignment   = max(0.0, 1.0 - deviation)
        alignments.append(alignment)

    if not alignments:
        return 50.0

    score = sum(alignments) / len(alignments) * 100
    return round(score, 2)


# ─────────────────────────────────────────
# COMPOSITE SCORE
# ─────────────────────────────────────────
def compute_resilience(
    city:             str,
    predictions:      list,
    signals:          list,
    incident_summary: dict,
    incident_count:   int,
) -> dict:
    """
    Computes the City Traffic Resilience Score (CTRS)
    for a single city.

    Returns
    -------
    dict with all four dimension scores,
    composite score, grade, and interpretation.
    """
    d1 = _recovery_speed_score(predictions)
    d2 = _network_redundancy_score(predictions, incident_count)
    d3 = _incident_absorption_score(incident_summary, predictions)
    d4 = _signal_adaptability_score(signals, predictions)

    composite = round(
        WEIGHTS["recovery_speed"]      * d1 +
        WEIGHTS["network_redundancy"]  * d2 +
        WEIGHTS["incident_absorption"] * d3 +
        WEIGHTS["signal_adaptability"] * d4,
        2
    )

    # Grade
    if composite >= 80:
        grade       = "A"
        grade_color = "#00FFAA"
        interpret   = "Highly resilient — rapid recovery expected"
    elif composite >= 65:
        grade       = "B"
        grade_color = "#7CFC00"
        interpret   = "Resilient — moderate recovery capacity"
    elif composite >= 50:
        grade       = "C"
        grade_color = "#FFD700"
        interpret   = "Moderately resilient — recovery may be slow"
    elif composite >= 35:
        grade       = "D"
        grade_color = "#FF8C00"
        interpret   = "Low resilience — significant intervention needed"
    else:
        grade       = "F"
        grade_color = "#FF4B4B"
        interpret   = "Critical — network unable to self-recover"

    # Recovery time estimate (minutes)
    avg_cong = (
        sum(p["congestion_pct"] for p in predictions) / len(predictions)
        if predictions else 50
    )
    recovery_time = int(
        15 + (1 - composite / 100) * 85 +
        (avg_cong / 100) * 30
    )

    return {
        "city":                city,
        "composite":           composite,
        "grade":               grade,
        "grade_color":         grade_color,
        "interpretation":      interpret,
        "recovery_time_min":   recovery_time,
        "dimensions": {
            "Recovery Speed":      d1,
            "Network Redundancy":  d2,
            "Incident Absorption": d3,
            "Signal Adaptability": d4,
        },
        "weights": WEIGHTS,
    }


def rank_cities(resilience_results: dict) -> list:
    """
    Ranks cities by composite resilience score.
    Returns sorted list of (city, score, grade) tuples.
    """
    ranked = sorted(
        [
            (city, res["composite"], res["grade"], res["grade_color"])
            for city, res in resilience_results.items()
        ],
        key=lambda x: x[1],
        reverse=True,
    )
    return [
        {
            "rank":        i + 1,
            "city":        r[0],
            "score":       r[1],
            "grade":       r[2],
            "grade_color": r[3],
        }
        for i, r in enumerate(ranked)
    ]


def multi_city_resilience(
    ml_predictions: dict,
    city_signals:   dict,
    city_incidents: dict,
    incident_risk:  dict,
) -> dict:
    """
    Computes resilience scores for all cities.
    Returns dict keyed by city name.
    """
    results = {}
    for city, preds in ml_predictions.items():
        if not preds:
            continue
        signals      = city_signals.get(city, [])
        inc_count    = len(city_incidents.get(city, []))
        inc_summary  = (
            incident_risk.get(city, {}).get("summary", {})
        )
        results[city] = compute_resilience(
            city             = city,
            predictions      = preds,
            signals          = signals,
            incident_summary = inc_summary,
            incident_count   = inc_count,
        )
    return results