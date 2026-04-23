# signal_simulation.py
import numpy as np
from datetime import datetime


# ─────────────────────────────────────────
# CONSTANTS
# ─────────────────────────────────────────
CYCLE_LENGTH       = 90    # seconds — total signal cycle
MIN_GREEN          = 15    # seconds
MAX_GREEN          = 75    # seconds
VEHICLES_PER_GREEN = 0.8   # vehicles cleared per second of green
ARRIVAL_RATE_PEAK  = 0.6   # vehicles arriving per second during peak
ARRIVAL_RATE_NORMAL= 0.3   # vehicles arriving per second off-peak
MAX_QUEUE          = 80    # maximum observable queue length


# ─────────────────────────────────────────
# CORE SIMULATION
# ─────────────────────────────────────────
def simulate_intersection(
    junction:       str,
    congestion_pct: float,
    incident_count: int,
    is_peak:        bool,
    current_green:  int,
    optimized_green: int,
    cycles:         int = 6,
) -> dict:
    """
    Simulates queue buildup and clearance over N signal cycles
    for both CURRENT and OPTIMIZED signal timing.

    Returns
    -------
    dict with per-cycle stats for both before and after scenarios
    """
    arrival_rate = ARRIVAL_RATE_PEAK if is_peak else ARRIVAL_RATE_NORMAL

    # Incident factor — incidents slow clearance
    clearance_factor = max(0.5, 1.0 - (incident_count * 0.05))

    def run_cycles(green_duration: int) -> dict:
        red_duration  = CYCLE_LENGTH - green_duration
        queue         = int(congestion_pct / 100 * MAX_QUEUE * 0.5)
        cycle_data    = []
        total_cleared = 0
        total_waited  = 0

        for cycle in range(cycles):
            # RED phase — queue builds
            arrivals_red = arrival_rate * red_duration
            queue        = min(queue + arrivals_red, MAX_QUEUE)

            # GREEN phase — queue clears
            clearance_rate  = VEHICLES_PER_GREEN * green_duration * clearance_factor
            cleared         = min(queue, clearance_rate)
            queue           = max(0, queue - cleared)

            # Arrivals during green also add to queue
            arrivals_green  = arrival_rate * green_duration * 0.4
            queue           = min(queue + arrivals_green, MAX_QUEUE)

            avg_wait        = round(
                red_duration * (queue / MAX_QUEUE + 0.3), 1
            )

            total_cleared  += cleared
            total_waited   += avg_wait

            cycle_data.append({
                "cycle":          cycle + 1,
                "queue_length":   round(queue, 1),
                "vehicles_cleared": round(cleared, 1),
                "avg_wait_sec":   avg_wait,
                "green_duration": green_duration,
                "red_duration":   red_duration,
            })

        return {
            "cycles":            cycle_data,
            "final_queue":       round(queue, 1),
            "total_cleared":     round(total_cleared, 1),
            "avg_wait_overall":  round(total_waited / cycles, 1),
            "efficiency":        round((total_cleared / (cycles * MAX_QUEUE)) * 100, 1),
        }

    before = run_cycles(current_green)
    after  = run_cycles(optimized_green)

    # Green wave score — how well this junction
    # can pass flow to downstream junctions
    green_wave_before = round(
        max(0, 100 - before["avg_wait_overall"] * 1.5), 1
    )
    green_wave_after  = round(
        max(0, 100 - after["avg_wait_overall"] * 1.5), 1
    )

    return {
        "junction":          junction,
        "is_peak":           is_peak,
        "current_green":     current_green,
        "optimized_green":   optimized_green,
        "before":            before,
        "after":             after,
        "queue_reduction":   round(before["final_queue"] - after["final_queue"], 1),
        "wait_reduction":    round(before["avg_wait_overall"] - after["avg_wait_overall"], 1),
        "efficiency_gain":   round(after["efficiency"] - before["efficiency"], 1),
        "green_wave_before": green_wave_before,
        "green_wave_after":  green_wave_after,
    }


def simulate_city_signals(
    city:        str,
    signals:     list,
    predictions: list,
    incidents:   list,
) -> list:
    """
    Runs intersection simulation for every junction in a city.
    Returns list of simulation result dicts.
    """
    from traffic_model import optimize_signal_timing

    pred_lookup = {p["label"]: p for p in predictions}
    inc_count   = len(incidents)
    results     = []

    for sig in signals:
        seg_pred    = pred_lookup.get(sig["junction"], {})
        cong_pct    = seg_pred.get("congestion_pct", 0)

        opt = optimize_signal_timing(
            cong_pct,
            inc_count,
            sig["green_duration"],
            sig["is_peak"],
        )

        result = simulate_intersection(
            junction        = sig["junction"],
            congestion_pct  = cong_pct,
            incident_count  = inc_count,
            is_peak         = sig["is_peak"],
            current_green   = sig["green_duration"],
            optimized_green = opt["recommended_green"],
            cycles          = 6,
        )
        result["opt_reason"] = opt["reason"]
        results.append(result)

    return results


def city_signal_summary(sim_results: list) -> dict:
    """
    Aggregates simulation results across all junctions in a city.
    """
    if not sim_results:
        return {}

    avg_queue_reduction = round(
        sum(r["queue_reduction"]  for r in sim_results) / len(sim_results), 1
    )
    avg_wait_reduction  = round(
        sum(r["wait_reduction"]   for r in sim_results) / len(sim_results), 1
    )
    avg_efficiency_gain = round(
        sum(r["efficiency_gain"]  for r in sim_results) / len(sim_results), 1
    )
    avg_gw_before = round(
        sum(r["green_wave_before"] for r in sim_results) / len(sim_results), 1
    )
    avg_gw_after  = round(
        sum(r["green_wave_after"]  for r in sim_results) / len(sim_results), 1
    )

    return {
        "avg_queue_reduction":  avg_queue_reduction,
        "avg_wait_reduction":   avg_wait_reduction,
        "avg_efficiency_gain":  avg_efficiency_gain,
        "green_wave_before":    avg_gw_before,
        "green_wave_after":     avg_gw_after,
        "junctions_simulated":  len(sim_results),
    }