# route_optimizer.py
import heapq
import math
from datetime import datetime


# ─────────────────────────────────────────
# ROAD NETWORK WITH DISTANCES
# Each edge: (neighbor, distance_km)
# ─────────────────────────────────────────
CITY_ROAD_NETWORK = {
    "Delhi": {
        "Connaught Place": [("ITO Bridge", 3.2),    ("GTK Road", 4.1)],
        "ITO Bridge":      [("Connaught Place", 3.2), ("NH-48 Gurgaon", 12.5),
                            ("Noida Link Road", 5.8)],
        "GTK Road":        [("Connaught Place", 4.1), ("Noida Link Road", 6.3)],
        "Noida Link Road": [("GTK Road", 6.3),        ("ITO Bridge", 5.8)],
        "NH-48 Gurgaon":   [("ITO Bridge", 12.5),     ("Connaught Place", 14.2)],
    },
    "Mumbai": {
        "Bandra-Kurla Complex":     [("Western Express Highway", 5.1),
                                     ("Jogeshwari-Vikhroli Link", 7.2)],
        "Western Express Highway":  [("Bandra-Kurla Complex", 5.1),
                                     ("Sion-Panvel Highway", 8.3)],
        "Eastern Freeway":          [("Sion-Panvel Highway", 4.2),
                                     ("Jogeshwari-Vikhroli Link", 9.1)],
        "Sion-Panvel Highway":      [("Western Express Highway", 8.3),
                                     ("Eastern Freeway", 4.2)],
        "Jogeshwari-Vikhroli Link": [("Bandra-Kurla Complex", 7.2),
                                     ("Eastern Freeway", 9.1)],
    },
    "Bengaluru": {
        "MG Road":         [("Outer Ring Road", 6.5), ("Hebbal Flyover", 8.2)],
        "Outer Ring Road": [("MG Road", 6.5),          ("Electronic City", 14.3)],
        "Hebbal Flyover":  [("MG Road", 8.2),          ("Whitefield Road", 16.1)],
        "Electronic City": [("Outer Ring Road", 14.3), ("Whitefield Road", 11.2)],
        "Whitefield Road": [("Hebbal Flyover", 16.1),  ("Electronic City", 11.2)],
    },
    "Hyderabad": {
        "Hitech City":     [("Ameerpet", 8.3),        ("Outer Ring Road", 18.5)],
        "Begumpet":        [("Ameerpet", 4.1),        ("PVNR Expressway", 6.8)],
        "PVNR Expressway": [("Begumpet", 6.8),        ("Outer Ring Road", 12.3)],
        "Ameerpet":        [("Hitech City", 8.3),     ("Begumpet", 4.1)],
        "Outer Ring Road": [("Hitech City", 18.5),    ("PVNR Expressway", 12.3)],
    },
    "Chennai": {
        "Anna Salai":             [("Kathipara Junction", 5.2),
                                   ("Poonamallee High Road", 7.8)],
        "Kathipara Junction":     [("Anna Salai", 5.2),
                                   ("Old Mahabalipuram Road", 9.4)],
        "Old Mahabalipuram Road": [("Kathipara Junction", 9.4),
                                   ("Rajiv Gandhi Salai", 6.1)],
        "Poonamallee High Road":  [("Anna Salai", 7.8),
                                   ("Rajiv Gandhi Salai", 11.2)],
        "Rajiv Gandhi Salai":     [("Old Mahabalipuram Road", 6.1),
                                   ("Poonamallee High Road", 11.2)],
    },
    "Kolkata": {
        "Esplanade":           [("Ultadanga Connector", 4.3), ("Park Street", 1.8)],
        "Ultadanga Connector": [("Esplanade", 4.3),           ("VIP Road", 5.6)],
        "EM Bypass":           [("VIP Road", 3.9),            ("Park Street", 7.2)],
        "VIP Road":            [("Ultadanga Connector", 5.6), ("EM Bypass", 3.9)],
        "Park Street":         [("Esplanade", 1.8),           ("EM Bypass", 7.2)],
    },
    "Pune": {
        "Shivajinagar":      [("Hinjewadi IT Park", 14.2), ("Nagar Road", 5.1)],
        "Hinjewadi IT Park": [("Shivajinagar", 14.2),      ("Katraj Bypass", 18.5)],
        "Katraj Bypass":     [("Hinjewadi IT Park", 18.5), ("Viman Nagar", 12.3)],
        "Nagar Road":        [("Shivajinagar", 5.1),       ("Viman Nagar", 8.4)],
        "Viman Nagar":       [("Katraj Bypass", 12.3),     ("Nagar Road", 8.4)],
    },
    "Ahmedabad": {
        "CG Road":                [("SG Highway", 6.8),
                                   ("Sardar Patel Ring Road", 9.2)],
        "Sardar Patel Ring Road": [("CG Road", 9.2),          ("NH-48", 11.4)],
        "SG Highway":             [("CG Road", 6.8),
                                   ("Narol-Isanpur Road", 14.6)],
        "NH-48":                  [("Sardar Patel Ring Road", 11.4),
                                   ("Narol-Isanpur Road", 8.3)],
        "Narol-Isanpur Road":     [("SG Highway", 14.6),      ("NH-48", 8.3)],
    },
}


def _default_network(segments: list) -> dict:
    """
    Builds a simple chain network for cities
    not explicitly defined above.
    Estimates distance from coordinates.
    """
    def haversine(lat1, lon1, lat2, lon2):
        R = 6371
        dlat = math.radians(lat2 - lat1)
        dlon = math.radians(lon2 - lon1)
        a = (math.sin(dlat/2)**2 +
             math.cos(math.radians(lat1)) *
             math.cos(math.radians(lat2)) *
             math.sin(dlon/2)**2)
        return R * 2 * math.asin(math.sqrt(a))

    network = {}
    for i, seg in enumerate(segments):
        label     = seg["label"]
        neighbors = []
        if i > 0:
            prev = segments[i-1]
            dist = haversine(seg["lat"], seg["lon"],
                             prev["lat"], prev["lon"])
            neighbors.append((prev["label"], round(dist, 2)))
        if i < len(segments) - 1:
            nxt  = segments[i+1]
            dist = haversine(seg["lat"], seg["lon"],
                             nxt["lat"],  nxt["lon"])
            neighbors.append((nxt["label"], round(dist, 2)))
        network[label] = neighbors
    return network


def get_network(city: str, segments: list) -> dict:
    return CITY_ROAD_NETWORK.get(city) or _default_network(segments)


# ─────────────────────────────────────────
# DIJKSTRA — DUAL MODE
# ─────────────────────────────────────────
def dijkstra(
    network:    dict,
    cong_map:   dict,
    source:     str,
    target:     str,
    mode:       str = "congestion",
) -> dict:
    """
    Dijkstra shortest path.

    mode = 'distance'   → weight = distance_km only
    mode = 'congestion' → weight = distance_km * congestion_multiplier

    congestion_multiplier = 1 + (congestion_pct / 100)
    so a road at 80% congestion costs 1.8x its distance.

    Returns
    -------
    {
        path        : list of segment labels,
        total_cost  : float,
        total_dist  : float (km),
        segment_details : list of dicts
    }
    """
    if source not in network or target not in network:
        return {"path": [], "total_cost": 0,
                "total_dist": 0, "segment_details": []}

    dist     = {node: float("inf") for node in network}
    prev     = {node: None         for node in network}
    raw_dist = {node: float("inf") for node in network}
    dist[source]     = 0
    raw_dist[source] = 0

    pq = [(0, source)]   # (cost, node)

    while pq:
        cost, node = heapq.heappop(pq)
        if cost > dist[node]:
            continue
        if node == target:
            break

        for neighbor, km in network.get(node, []):
            cong_pct = cong_map.get(neighbor, 20)

            if mode == "congestion":
                multiplier = 1.0 + (cong_pct / 100)
            else:
                multiplier = 1.0

            edge_cost = km * multiplier
            new_cost  = dist[node] + edge_cost
            new_dist  = raw_dist[node] + km

            if new_cost < dist[neighbor]:
                dist[neighbor]     = new_cost
                raw_dist[neighbor] = new_dist
                prev[neighbor]     = node
                heapq.heappush(pq, (new_cost, neighbor))

    # Reconstruct path
    path = []
    node = target
    while node is not None:
        path.append(node)
        node = prev[node]
    path.reverse()

    if path[0] != source:
        return {"path": [], "total_cost": 0,
                "total_dist": 0, "segment_details": []}

    # Build segment details
    segment_details = []
    for i, label in enumerate(path):
        cong = cong_map.get(label, 20)
        segment_details.append({
            "order":          i + 1,
            "label":          label,
            "congestion_pct": cong,
            "status": (
                "🟢 Clear"    if cong < 33 else
                "🟡 Moderate" if cong < 66 else
                "🔴 Heavy"
            ),
        })

    return {
        "path":            path,
        "total_cost":      round(dist[target], 3),
        "total_dist":      round(raw_dist[target], 2),
        "segment_details": segment_details,
    }


# ─────────────────────────────────────────
# MAIN OPTIMIZER
# ─────────────────────────────────────────
def find_best_route(
    city:     str,
    segments: list,
    source:   str,
    target:   str,
) -> dict:
    """
    Finds and compares:
      1. Shortest path (distance only)
      2. Least congested path (congestion-weighted)

    Returns full comparison dict.
    """
    network  = get_network(city, segments)
    cong_map = {s["label"]: s["congestion_pct"] for s in segments}

    shortest  = dijkstra(network, cong_map, source, target, mode="distance")
    optimized = dijkstra(network, cong_map, source, target, mode="congestion")

    # Estimate travel times (assume free flow ~50 km/h)
    FREE_FLOW_SPEED = 50.0

    def travel_time(dist_km, avg_cong_pct):
        effective_speed = FREE_FLOW_SPEED * (1 - avg_cong_pct / 200)
        return round((dist_km / max(effective_speed, 5)) * 60, 1)

    def avg_cong(details):
        if not details:
            return 0
        return round(
            sum(d["congestion_pct"] for d in details) / len(details), 1
        )

    short_cong  = avg_cong(shortest["segment_details"])
    opt_cong    = avg_cong(optimized["segment_details"])

    short_time  = travel_time(shortest["total_dist"],  short_cong)
    opt_time    = travel_time(optimized["total_dist"], opt_cong)

    time_saved  = round(short_time - opt_time, 1)
    cong_saved  = round(short_cong - opt_cong, 1)

    return {
        "source":    source,
        "target":    target,
        "city":      city,
        "shortest":  {**shortest,
                      "avg_congestion": short_cong,
                      "est_time_min":   short_time},
        "optimized": {**optimized,
                      "avg_congestion": opt_cong,
                      "est_time_min":   opt_time},
        "time_saved_min":  time_saved,
        "cong_reduction":  cong_saved,
        "recommendation": (
            "optimized" if opt_time < short_time else "shortest"
        ),
    }