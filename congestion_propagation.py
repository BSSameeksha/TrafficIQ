# congestion_propagation.py
import numpy as np
from datetime import datetime


# ─────────────────────────────────────────
# ROAD NETWORK GRAPH
# Each city has a simple adjacency list
# representing which segments are connected
# ─────────────────────────────────────────
CITY_GRAPH = {
    "Delhi": {
        "Connaught Place":  ["ITO Bridge", "GTK Road"],
        "ITO Bridge":       ["Connaught Place", "NH-48 Gurgaon"],
        "GTK Road":         ["Connaught Place", "Noida Link Road"],
        "Noida Link Road":  ["GTK Road", "ITO Bridge"],
        "NH-48 Gurgaon":    ["ITO Bridge", "Connaught Place"],
    },
    "Mumbai": {
        "Bandra-Kurla Complex":      ["Western Express Highway", "Jogeshwari-Vikhroli Link"],
        "Western Express Highway":   ["Bandra-Kurla Complex", "Sion-Panvel Highway"],
        "Eastern Freeway":           ["Sion-Panvel Highway", "Jogeshwari-Vikhroli Link"],
        "Sion-Panvel Highway":       ["Western Express Highway", "Eastern Freeway"],
        "Jogeshwari-Vikhroli Link":  ["Bandra-Kurla Complex", "Eastern Freeway"],
    },
    "Bengaluru": {
        "MG Road":          ["Outer Ring Road", "Hebbal Flyover"],
        "Outer Ring Road":  ["MG Road", "Electronic City"],
        "Hebbal Flyover":   ["MG Road", "Whitefield Road"],
        "Electronic City":  ["Outer Ring Road", "Whitefield Road"],
        "Whitefield Road":  ["Hebbal Flyover", "Electronic City"],
    },
    "Hyderabad": {
        "Hitech City":      ["Ameerpet", "Outer Ring Road"],
        "Begumpet":         ["Ameerpet", "PVNR Expressway"],
        "PVNR Expressway":  ["Begumpet", "Outer Ring Road"],
        "Ameerpet":         ["Hitech City", "Begumpet"],
        "Outer Ring Road":  ["Hitech City", "PVNR Expressway"],
    },
    "Chennai": {
        "Anna Salai":               ["Kathipara Junction", "Poonamallee High Road"],
        "Kathipara Junction":       ["Anna Salai", "Old Mahabalipuram Road"],
        "Old Mahabalipuram Road":   ["Kathipara Junction", "Rajiv Gandhi Salai"],
        "Poonamallee High Road":    ["Anna Salai", "Rajiv Gandhi Salai"],
        "Rajiv Gandhi Salai":       ["Old Mahabalipuram Road", "Poonamallee High Road"],
    },
    "Kolkata": {
        "Esplanade":            ["Ultadanga Connector", "Park Street"],
        "Ultadanga Connector":  ["Esplanade", "VIP Road"],
        "EM Bypass":            ["VIP Road", "Park Street"],
        "VIP Road":             ["Ultadanga Connector", "EM Bypass"],
        "Park Street":          ["Esplanade", "EM Bypass"],
    },
    "Pune": {
        "Shivajinagar":     ["Hinjewadi IT Park", "Nagar Road"],
        "Hinjewadi IT Park": ["Shivajinagar", "Katraj Bypass"],
        "Katraj Bypass":    ["Hinjewadi IT Park", "Viman Nagar"],
        "Nagar Road":       ["Shivajinagar", "Viman Nagar"],
        "Viman Nagar":      ["Katraj Bypass", "Nagar Road"],
    },
    "Ahmedabad": {
        "CG Road":                  ["SG Highway", "Sardar Patel Ring Road"],
        "Sardar Patel Ring Road":   ["CG Road", "NH-48"],
        "SG Highway":               ["CG Road", "Narol-Isanpur Road"],
        "NH-48":                    ["Sardar Patel Ring Road", "Narol-Isanpur Road"],
        "Narol-Isanpur Road":       ["SG Highway", "NH-48"],
    },
}

# Default graph for cities not explicitly defined
def _default_graph(segments: list) -> dict:
    """Chain segments in a simple linear graph."""
    labels = [s[2] for s in segments]
    graph  = {}
    for i, label in enumerate(labels):
        neighbors = []
        if i > 0:
            neighbors.append(labels[i - 1])
        if i < len(labels) - 1:
            neighbors.append(labels[i + 1])
        graph[label] = neighbors
    return graph


def get_graph(city: str, segments: list) -> dict:
    return CITY_GRAPH.get(city) or _default_graph(segments)


# ─────────────────────────────────────────
# PROPAGATION ENGINE
# ─────────────────────────────────────────
PROPAGATION_DECAY   = 0.65   # congestion decays 35% per hop
PROPAGATION_STEPS   = 3      # simulate 3 time steps (~15 min each)
HIGH_CONG_THRESHOLD = 55.0   # % above which propagation triggers


def simulate_propagation(
    segments:    list,
    city:        str,
    steps:       int = PROPAGATION_STEPS,
) -> list[dict]:
    """
    Simulates how congestion spreads across connected road segments.

    Parameters
    ----------
    segments : list of dicts from get_city_traffic()
               each must have 'label' and 'congestion_pct'
    city     : city name
    steps    : number of 15-min time steps to simulate

    Returns
    -------
    List of dicts — one per (segment, step) with propagated congestion_pct
    """
    graph    = get_graph(city, [(s["lat"], s["lon"], s["label"]) for s in segments])
    seg_map  = {s["label"]: s["congestion_pct"] for s in segments}
    coord_map = {s["label"]: (s["lat"], s["lon"]) for s in segments}

    history  = []   # list of {step, label, congestion_pct, lat, lon}

    # Step 0 — actual observed state
    for label, cong in seg_map.items():
        history.append({
            "step":           0,
            "label":          label,
            "congestion_pct": round(cong, 2),
            "lat":            coord_map[label][0],
            "lon":            coord_map[label][1],
        })

    current_state = dict(seg_map)

    for step in range(1, steps + 1):
        next_state = dict(current_state)

        for label, cong in current_state.items():
            if cong >= HIGH_CONG_THRESHOLD:
                neighbors = graph.get(label, [])
                for neighbor in neighbors:
                    if neighbor in next_state:
                        # Propagate decayed congestion to neighbor
                        propagated = cong * PROPAGATION_DECAY
                        # Only raise neighbor congestion, never lower it
                        next_state[neighbor] = min(
                            100.0,
                            max(next_state[neighbor], propagated)
                        )

        # Natural decay on non-source segments
        for label in next_state:
            if current_state[label] < HIGH_CONG_THRESHOLD:
                next_state[label] = max(
                    0.0,
                    next_state[label] * 0.92   # 8% natural recovery per step
                )

        for label, cong in next_state.items():
            history.append({
                "step":           step,
                "label":          label,
                "congestion_pct": round(cong, 2),
                "lat":            coord_map.get(label, (0, 0))[0],
                "lon":            coord_map.get(label, (0, 0))[1],
            })

        current_state = next_state

    return history


def propagation_summary(history: list[dict]) -> dict:
    """
    Returns a summary of propagation results:
    - which segments got worse
    - peak congestion per segment across all steps
    - overall spread risk
    """
    from collections import defaultdict
    by_segment = defaultdict(list)

    for rec in history:
        by_segment[rec["label"]].append(rec["congestion_pct"])

    summary = {}
    for label, values in by_segment.items():
        initial = values[0]
        peak    = max(values)
        final   = values[-1]
        summary[label] = {
            "initial":    initial,
            "peak":       peak,
            "final":      final,
            "worsened":   peak > initial + 5,
            "delta":      round(peak - initial, 2),
        }

    # Overall spread risk
    worsened_count = sum(1 for v in summary.values() if v["worsened"])
    total          = len(summary)
    spread_risk    = round((worsened_count / total) * 100, 1) if total else 0

    return {
        "segments":    summary,
        "spread_risk": spread_risk,
        "worsened_count": worsened_count,
        "total_segments": total,
    }