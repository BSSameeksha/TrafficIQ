# carbon_estimator.py
"""
Carbon Emission Estimator for TrafficAI
----------------------------------------
Uses the VSP (Vehicle Specific Power) inspired model
simplified for aggregate road-segment estimation.

Key formula:
    Base emission rate (g CO2/km) increases as speed
    deviates from the optimal fuel-efficiency speed (~60 km/h).
    Congestion multiplier further increases emissions due to
    stop-and-go driving behaviour.

References (for paper citation):
    - ARAI (Automotive Research Association of India) fuel economy norms
    - IPCC emission factor for petrol vehicles: ~2.31 kg CO2/litre
    - Indian average fuel consumption curve (CAFE standards 2022)
"""

import math


# ─────────────────────────────────────────
# EMISSION CONSTANTS
# ─────────────────────────────────────────

# Base emission rate at optimal speed (g CO2 / km)
BASE_EMISSION_RATE   = 120.0   # grams CO2/km at free-flow

# Optimal speed for minimum emissions (km/h)
OPTIMAL_SPEED        = 60.0

# Stop-and-go penalty per 10% congestion above 40%
STOP_GO_PENALTY      = 0.04    # 4% increase per 10% congestion

# Average road segment length (km) — used when real length unavailable
DEFAULT_SEGMENT_LEN  = 3.5

# Average vehicle mix on Indian urban roads
# (petrol 65%, diesel 25%, CNG 7%, EV 3%)
VEHICLE_MIX_FACTOR   = 1.08    # weighted emission multiplier

# Average vehicles per segment per hour at different congestion levels
VEHICLES_PER_HOUR = {
    "Low":      800,
    "Moderate": 1400,
    "High":     2000,
}


# ─────────────────────────────────────────
# CORE EMISSION MODEL
# ─────────────────────────────────────────
def emission_rate_gkm(current_speed: float, congestion_pct: float) -> float:
    """
    Calculates emission rate in grams of CO2 per km per vehicle.

    The emission curve is U-shaped:
    - Very slow speeds (stop-and-go) → high emissions
    - Optimal speed (~60 km/h)       → minimum emissions
    - Very high speeds                → slightly higher emissions

    Parameters
    ----------
    current_speed   : float  (km/h)
    congestion_pct  : float  (0–100)

    Returns
    -------
    float : grams CO2 per km per vehicle
    """
    speed = max(current_speed, 1.0)

    # Speed deviation penalty (parabolic curve)
    speed_deviation  = abs(speed - OPTIMAL_SPEED) / OPTIMAL_SPEED
    speed_penalty    = 1.0 + (speed_deviation ** 1.6)

    # Stop-and-go penalty kicks in above 40% congestion
    excess_cong      = max(0, congestion_pct - 40) / 10
    stop_go_factor   = 1.0 + (excess_cong * STOP_GO_PENALTY)

    rate = (BASE_EMISSION_RATE
            * speed_penalty
            * stop_go_factor
            * VEHICLE_MIX_FACTOR)

    return round(rate, 2)


def segment_emissions(
    label:          str,
    current_speed:  float,
    free_flow_speed: float,
    congestion_pct: float,
    class_label:    str,
    segment_len_km: float = DEFAULT_SEGMENT_LEN,
) -> dict:
    """
    Estimates total CO2 emissions for one road segment per hour.

    Returns
    -------
    dict with per-vehicle and total emission stats
    """
    rate_per_vehicle = emission_rate_gkm(current_speed, congestion_pct)

    # What emissions WOULD be at free-flow speed
    rate_freeflow    = emission_rate_gkm(free_flow_speed, 0)

    vehicles_hr      = VEHICLES_PER_HOUR.get(class_label, 1200)

    # Total emissions this segment, this hour (kg CO2)
    total_kg_hr      = round(
        rate_per_vehicle * segment_len_km * vehicles_hr / 1000, 2
    )
    freeflow_kg_hr   = round(
        rate_freeflow * segment_len_km * vehicles_hr / 1000, 2
    )
    excess_kg_hr     = round(max(0, total_kg_hr - freeflow_kg_hr), 2)
    excess_pct       = round(
        (excess_kg_hr / freeflow_kg_hr * 100) if freeflow_kg_hr > 0 else 0, 1
    )

    return {
        "label":              label,
        "current_speed":      current_speed,
        "congestion_pct":     congestion_pct,
        "rate_per_vehicle":   rate_per_vehicle,
        "rate_freeflow":      rate_freeflow,
        "vehicles_per_hour":  vehicles_hr,
        "total_co2_kg_hr":    total_kg_hr,
        "freeflow_co2_kg_hr": freeflow_kg_hr,
        "excess_co2_kg_hr":   excess_kg_hr,
        "excess_pct":         excess_pct,
        "segment_len_km":     segment_len_km,
    }


def city_emissions(city: str, predictions: list) -> dict:
    """
    Computes emission stats for all segments in a city.

    Returns
    -------
    dict with per-segment breakdown and city-level totals
    """
    segments   = []
    total_co2  = 0.0
    excess_co2 = 0.0
    freeflow_co2 = 0.0

    for p in predictions:
        seg = segment_emissions(
            label           = p["label"],
            current_speed   = p["current_speed"],
            free_flow_speed = p["free_flow_speed"],
            congestion_pct  = p["congestion_pct"],
            class_label     = p["class_label"],
        )
        segments.append(seg)
        total_co2    += seg["total_co2_kg_hr"]
        excess_co2   += seg["excess_co2_kg_hr"]
        freeflow_co2 += seg["freeflow_co2_kg_hr"]

    # Daily estimate (assume 10 active traffic hours/day)
    ACTIVE_HOURS   = 10
    total_co2_day  = round(total_co2  * ACTIVE_HOURS, 1)
    excess_co2_day = round(excess_co2 * ACTIVE_HOURS, 1)

    # CO2 saving potential if signal optimizer deployed
    # Assume optimizer reduces congestion by avg 18%
    OPTIMIZER_REDUCTION = 0.18
    saving_potential_hr  = round(excess_co2  * OPTIMIZER_REDUCTION, 2)
    saving_potential_day = round(excess_co2_day * OPTIMIZER_REDUCTION, 1)

    # Equivalent trees needed to absorb excess daily CO2
    # Average tree absorbs ~21 kg CO2/year → ~0.0575 kg/day
    CO2_PER_TREE_DAY = 0.0575
    trees_equivalent = int(excess_co2_day / CO2_PER_TREE_DAY)

    emission_index = round(
        (total_co2 / freeflow_co2 * 100) if freeflow_co2 > 0 else 100, 1
    )

    return {
        "city":                  city,
        "segments":              segments,
        "total_co2_kg_hr":       round(total_co2,  2),
        "freeflow_co2_kg_hr":    round(freeflow_co2, 2),
        "excess_co2_kg_hr":      round(excess_co2, 2),
        "total_co2_kg_day":      total_co2_day,
        "excess_co2_kg_day":     excess_co2_day,
        "saving_potential_hr":   saving_potential_hr,
        "saving_potential_day":  saving_potential_day,
        "trees_equivalent":      trees_equivalent,
        "emission_index":        emission_index,
    }


def multi_city_emissions(ml_predictions: dict) -> dict:
    """
    Runs emission estimation for all cities.
    Returns dict keyed by city name.
    """
    return {
        city: city_emissions(city, preds)
        for city, preds in ml_predictions.items()
        if preds
    }


def emission_grade(emission_index: float) -> tuple:
    """
    Assigns a letter grade to city emission performance.
    Returns (grade, color, description)
    """
    if emission_index < 115:
        return ("A", "#00FFAA", "Excellent — near free-flow emissions")
    elif emission_index < 130:
        return ("B", "#7CFC00", "Good — moderate excess emissions")
    elif emission_index < 150:
        return ("C", "#FFD700", "Fair — noticeable congestion penalty")
    elif emission_index < 175:
        return ("D", "#FF8C00", "Poor — heavy congestion impact")
    else:
        return ("F", "#FF4B4B", "Critical — severe emission excess")