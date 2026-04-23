# report_generator.py
"""
PDF Report Generator for TrafficAI
-------------------------------------
Generates a formatted research-grade PDF report
from the current session data.

Uses ReportLab — a pure Python PDF library,
no external services required.
"""

import io
import os
from datetime import datetime

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table,
    TableStyle, HRFlowable, PageBreak,
)
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT


# ─────────────────────────────────────────
# COLOUR PALETTE
# ─────────────────────────────────────────
C_GREEN  = colors.HexColor("#00FFAA")
C_RED    = colors.HexColor("#FF4B4B")
C_YELLOW = colors.HexColor("#FFD700")
C_BLUE   = colors.HexColor("#1c7ed6")
C_DARK   = colors.HexColor("#0e1117")
C_MID    = colors.HexColor("#1c1f26")
C_LIGHT  = colors.HexColor("#aaaaaa")
C_WHITE  = colors.white
C_PURPLE = colors.HexColor("#a78bfa")


# ─────────────────────────────────────────
# STYLES
# ─────────────────────────────────────────
def _build_styles():
    base = getSampleStyleSheet()
    styles = {
        "title": ParagraphStyle(
            "title",
            fontSize=22, fontName="Helvetica-Bold",
            textColor=C_GREEN, alignment=TA_CENTER,
            spaceAfter=6,
        ),
        "subtitle": ParagraphStyle(
            "subtitle",
            fontSize=12, fontName="Helvetica",
            textColor=C_LIGHT, alignment=TA_CENTER,
            spaceAfter=4,
        ),
        "h1": ParagraphStyle(
            "h1",
            fontSize=14, fontName="Helvetica-Bold",
            textColor=C_GREEN, spaceBefore=14, spaceAfter=4,
        ),
        "h2": ParagraphStyle(
            "h2",
            fontSize=11, fontName="Helvetica-Bold",
            textColor=C_YELLOW, spaceBefore=8, spaceAfter=3,
        ),
        "body": ParagraphStyle(
            "body",
            fontSize=9, fontName="Helvetica",
            textColor=C_LIGHT, spaceAfter=3,
            leading=13,
        ),
        "caption": ParagraphStyle(
            "caption",
            fontSize=8, fontName="Helvetica-Oblique",
            textColor=C_LIGHT, spaceAfter=2,
        ),
        "metric": ParagraphStyle(
            "metric",
            fontSize=10, fontName="Helvetica-Bold",
            textColor=C_WHITE, spaceAfter=2,
        ),
        "right": ParagraphStyle(
            "right",
            fontSize=8, fontName="Helvetica",
            textColor=C_LIGHT, alignment=TA_RIGHT,
        ),
    }
    return styles


# ─────────────────────────────────────────
# TABLE STYLE HELPERS
# ─────────────────────────────────────────
def _dark_table_style(header_color=None):
    hc = header_color or C_MID
    return TableStyle([
        ("BACKGROUND",  (0, 0), (-1, 0),  hc),
        ("TEXTCOLOR",   (0, 0), (-1, 0),  C_GREEN),
        ("FONTNAME",    (0, 0), (-1, 0),  "Helvetica-Bold"),
        ("FONTSIZE",    (0, 0), (-1, 0),  9),
        ("BACKGROUND",  (0, 1), (-1, -1), C_DARK),
        ("TEXTCOLOR",   (0, 1), (-1, -1), C_LIGHT),
        ("FONTNAME",    (0, 1), (-1, -1), "Helvetica"),
        ("FONTSIZE",    (0, 1), (-1, -1), 8),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1),
         [C_DARK, C_MID]),
        ("GRID",        (0, 0), (-1, -1),
         0.3, colors.HexColor("#2a2d36")),
        ("VALIGN",      (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING",  (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
    ])


def _color_for_value(val, low=33, high=66):
    """Returns green/yellow/red color based on value thresholds."""
    if val < low:
        return C_GREEN
    elif val < high:
        return C_YELLOW
    return C_RED


# ─────────────────────────────────────────
# SECTION BUILDERS
# ─────────────────────────────────────────
def _cover_page(elements, styles, session_id, cities):
    elements.append(Spacer(1, 2*cm))
    elements.append(Paragraph("🚦 TrafficAI India", styles["title"]))
    elements.append(Paragraph(
        "Real-Time Traffic Intelligence Report",
        styles["subtitle"]
    ))
    elements.append(Spacer(1, 0.3*cm))
    elements.append(HRFlowable(
        width="100%", thickness=1,
        color=C_GREEN, spaceAfter=8
    ))
    elements.append(Spacer(1, 0.5*cm))

    meta = [
        ["Session ID",    session_id],
        ["Generated",     datetime.now().strftime("%d %B %Y  %H:%M:%S")],
        ["Cities",        ", ".join(cities)],
        ["Data Source",   "TomTom Traffic API v4/v5"],
        ["ML Models",     "RandomForest · XGBoost · IsolationForest"],
        ["Framework",     "TrafficAI v2.0 — Research Edition"],
    ]
    t = Table(meta, colWidths=[5*cm, 11*cm])
    t.setStyle(_dark_table_style())
    elements.append(t)
    elements.append(Spacer(1, 1*cm))

    elements.append(Paragraph(
        "This report was auto-generated by the TrafficAI system. "
        "It contains real-time traffic flow data, ML-based congestion "
        "predictions, signal optimisation recommendations, incident "
        "analysis, carbon emission estimates, and city resilience "
        "scores for the monitored cities.",
        styles["body"]
    ))
    elements.append(PageBreak())


def _executive_summary(
    elements, styles,
    health_data, resilience_data,
    nat_summary,
):
    elements.append(Paragraph(
        "1. Executive Summary", styles["h1"]
    ))
    elements.append(HRFlowable(
        width="100%", thickness=0.5,
        color=C_GREEN, spaceAfter=6
    ))

    if nat_summary:
        elements.append(Paragraph(
            f"National Average Traffic Health Score: "
            f"{nat_summary.get('national_avg', 'N/A')} / 100",
            styles["metric"]
        ))
        elements.append(Paragraph(
            f"Healthiest City: "
            f"{nat_summary.get('healthiest_city', 'N/A')} "
            f"(Score: {nat_summary.get('healthiest_score', 'N/A')})",
            styles["body"]
        ))
        elements.append(Paragraph(
            f"Most Congested City: "
            f"{nat_summary.get('worst_city', 'N/A')} "
            f"(Score: {nat_summary.get('worst_score', 'N/A')})",
            styles["body"]
        ))
        elements.append(Spacer(1, 0.3*cm))

    if health_data:
        headers = [
            "City", "THS", "Grade", "Status",
            "Avg Cong%", "Avg TTI", "Anomalies"
        ]
        rows = [headers]
        for city, h in health_data.items():
            rows.append([
                city,
                str(h["score"]),
                h["grade"],
                h["status"],
                f"{h['avg_cong']}%",
                str(h["avg_tti"]),
                str(h["anomalies"]),
            ])
        t = Table(rows, colWidths=[
            3.5*cm, 1.5*cm, 1.5*cm,
            2.5*cm, 2.5*cm, 2*cm, 2.5*cm
        ])
        t.setStyle(_dark_table_style())
        elements.append(t)

    elements.append(PageBreak())


def _city_section(
    elements, styles,
    city, preds, incidents,
    signals, ml_preds,
):
    elements.append(Paragraph(
        f"2. City Report — {city}", styles["h1"]
    ))
    elements.append(HRFlowable(
        width="100%", thickness=0.5,
        color=C_GREEN, spaceAfter=6
    ))

    if not preds:
        elements.append(Paragraph(
            "No data available for this city.",
            styles["body"]
        ))
        elements.append(PageBreak())
        return

    # ── SEGMENT TABLE ──
    elements.append(Paragraph(
        "2.1 Road Segment Traffic Flow", styles["h2"]
    ))
    headers = [
        "Segment", "Speed", "FFS",
        "Cong%", "TTI", "Class", "Anomaly"
    ]
    rows = [headers]
    for p in preds:
        rows.append([
            p.get("label", "")[:22],
            f"{p.get('current_speed', '')} km/h",
            f"{p.get('free_flow_speed', '')} km/h",
            f"{p.get('congestion_pct', '')}%",
            str(p.get("tti", "")),
            p.get("class_label", ""),
            "Yes" if p.get("is_anomaly") else "No",
        ])
    t = Table(rows, colWidths=[
        4.5*cm, 2*cm, 2*cm,
        1.8*cm, 1.5*cm, 2.2*cm, 1.8*cm
    ])
    t.setStyle(_dark_table_style())
    elements.append(t)
    elements.append(Spacer(1, 0.4*cm))

    # ── ML PREDICTIONS ──
    elements.append(Paragraph(
        "2.2 ML Prediction Summary", styles["h2"]
    ))
    avg_tti   = round(
        sum(p.get("tti", 1) for p in preds) / len(preds), 3
    )
    avg_cong  = round(
        sum(p.get("congestion_pct", 0) for p in preds) / len(preds), 1
    )
    avg_speed = round(
        sum(p.get("current_speed", 0) for p in preds) / len(preds), 1
    )
    anomalies = sum(1 for p in preds if p.get("is_anomaly"))
    dominant  = max(
        set(p.get("class_label", "Low") for p in preds),
        key=lambda l: sum(
            1 for p in preds if p.get("class_label") == l
        )
    )

    ml_summary = [
        ["Metric",              "Value"],
        ["Avg Current Speed",   f"{avg_speed} km/h"],
        ["Avg Congestion",      f"{avg_cong}%"],
        ["Avg TTI",             str(avg_tti)],
        ["Anomalies Detected",  str(anomalies)],
        ["Dominant Class",      dominant],
        ["Active Incidents",    str(len(incidents))],
    ]
    t2 = Table(ml_summary, colWidths=[7*cm, 9*cm])
    t2.setStyle(_dark_table_style())
    elements.append(t2)
    elements.append(Spacer(1, 0.4*cm))

    # ── INCIDENTS ──
    if incidents:
        elements.append(Paragraph(
            "2.3 Active Incidents", styles["h2"]
        ))
        inc_headers = [
            "Severity", "Type", "Description", "Clearance"
        ]
        inc_rows = [inc_headers]
        for inc in incidents[:10]:
            inc_rows.append([
                inc.get("severity",      "Unknown"),
                inc.get("incident_type", "Unknown"),
                str(inc.get("description", ""))[:35],
                f"{inc.get('clearance_min', '?')} min",
            ])
        t3 = Table(inc_rows, colWidths=[
            2.5*cm, 2.5*cm, 8*cm, 3*cm
        ])
        t3.setStyle(_dark_table_style())
        elements.append(t3)
        elements.append(Spacer(1, 0.4*cm))

    # ── SIGNALS ──
    if signals:
        elements.append(Paragraph(
            "2.4 Signal Status", styles["h2"]
        ))
        sig_headers = [
            "Junction", "State", "Green (s)",
            "Red (s)", "Queue"
        ]
        sig_rows = [sig_headers]
        for sig in signals:
            sig_rows.append([
                sig.get("junction", "")[:25],
                sig.get("state",    ""),
                str(sig.get("green_duration", "")),
                str(sig.get("red_duration",   "")),
                str(sig.get("queue_length",   "")),
            ])
        t4 = Table(sig_rows, colWidths=[
            5*cm, 2*cm, 2.5*cm, 2.5*cm, 2*cm
        ])
        t4.setStyle(_dark_table_style())
        elements.append(t4)

    elements.append(PageBreak())


def _resilience_section(elements, styles, resilience_data, ranked):
    elements.append(Paragraph(
        "3. City Traffic Resilience Scores (CTRS)",
        styles["h1"]
    ))
    elements.append(HRFlowable(
        width="100%", thickness=0.5,
        color=C_GREEN, spaceAfter=6
    ))
    elements.append(Paragraph(
        "The City Traffic Resilience Score (CTRS) is an original "
        "composite metric measuring each city's ability to absorb "
        "traffic disruptions and return to normal flow. "
        "Four dimensions: Recovery Speed (35%), Network Redundancy "
        "(25%), Incident Absorption (25%), Signal Adaptability (15%).",
        styles["body"]
    ))
    elements.append(Spacer(1, 0.3*cm))

    headers = [
        "Rank", "City", "CTRS", "Grade",
        "Recovery", "Redundancy",
        "Inc. Absorb", "Sig. Adapt",
        "Recovery Time"
    ]
    rows = [headers]
    for r in ranked:
        city = r["city"]
        res  = resilience_data.get(city, {})
        dims = res.get("dimensions", {})
        rows.append([
            str(r["rank"]),
            city,
            str(r["score"]),
            r["grade"],
            str(dims.get("Recovery Speed",      "")),
            str(dims.get("Network Redundancy",  "")),
            str(dims.get("Incident Absorption", "")),
            str(dims.get("Signal Adaptability", "")),
            f"{res.get('recovery_time_min', '')} min",
        ])

    t = Table(rows, colWidths=[
        1*cm, 3*cm, 1.5*cm, 1.5*cm,
        2*cm, 2.3*cm, 2.3*cm, 2.3*cm, 2.1*cm
    ])
    t.setStyle(_dark_table_style())
    elements.append(t)
    elements.append(PageBreak())


def _carbon_section(elements, styles, emission_data):
    elements.append(Paragraph(
        "4. Carbon Emission Analysis", styles["h1"]
    ))
    elements.append(HRFlowable(
        width="100%", thickness=0.5,
        color=C_GREEN, spaceAfter=6
    ))
    elements.append(Paragraph(
        "CO₂ emissions estimated using a VSP-inspired model. "
        "Excess emissions represent the additional CO₂ produced "
        "due to congestion vs free-flow conditions. Saving potential "
        "assumes 18% congestion reduction via AI signal optimisation.",
        styles["body"]
    ))
    elements.append(Spacer(1, 0.3*cm))

    headers = [
        "City", "Total CO₂/hr",
        "Excess CO₂/hr", "Saving/hr",
        "Emission Index", "Grade",
        "Trees/day"
    ]
    rows = [headers]
    for city, em in emission_data.items():
        from carbon_estimator import emission_grade
        grade, _, _ = emission_grade(em["emission_index"])
        rows.append([
            city,
            f"{em['total_co2_kg_hr']} kg",
            f"{em['excess_co2_kg_hr']} kg",
            f"{em['saving_potential_hr']} kg",
            str(em["emission_index"]),
            grade,
            str(em["trees_equivalent"]),
        ])

    t = Table(rows, colWidths=[
        3*cm, 2.5*cm, 2.5*cm,
        2.2*cm, 2.5*cm, 1.5*cm, 1.8*cm
    ])
    t.setStyle(_dark_table_style())
    elements.append(t)
    elements.append(PageBreak())


def _methodology_section(elements, styles):
    elements.append(Paragraph(
        "5. Methodology", styles["h1"]
    ))
    elements.append(HRFlowable(
        width="100%", thickness=0.5,
        color=C_GREEN, spaceAfter=6
    ))

    sections = [
        ("5.1 Data Collection",
         "Real-time traffic flow and incident data is collected "
         "from the TomTom Traffic API (v4 for flow, v5 for incidents) "
         "for 5 key road segments per city. Flow data includes current "
         "speed, free-flow speed, and confidence scores. Incident data "
         "includes type, severity, and geographic coordinates."),

        ("5.2 ML Pipeline",
         "Three models are deployed: (1) RandomForestClassifier for "
         "congestion level classification (Low/Moderate/High), "
         "(2) XGBRegressor for Travel Time Index regression, and "
         "(3) IsolationForest for anomaly detection. All models are "
         "trained on 2,000 synthetic samples generated with realistic "
         "Indian urban traffic patterns and retrained when real "
         "historical data accumulates via the CSV logger."),

        ("5.3 Signal Optimisation",
         "A rule-based heuristic optimizer adjusts green phase "
         "durations based on real-time congestion percentage, "
         "incident count, and peak-hour status. Queue dynamics are "
         "simulated across 6 signal cycles using a fluid-flow model "
         "with calibrated arrival and clearance rates."),

        ("5.4 Congestion Propagation",
         "A decay-based diffusion model simulates how congestion "
         "spreads across connected road segments. Segments above "
         "55% congestion propagate to neighbors with 35% decay "
         "per hop. Non-source segments recover at 8% per time step."),

        ("5.5 Probabilistic Forecasting",
         "6-hour forecasts use Monte Carlo sampling (N=100) with "
         "calibrated Gaussian perturbations (speed σ=8%, confidence "
         "σ=0.05) and Poisson incident noise. Uncertainty bounds "
         "represent the 10th–90th percentile range and widen "
         "proportionally with forecast horizon."),

        ("5.6 Carbon Estimation",
         "CO₂ emissions are estimated using a VSP-inspired model "
         "where emission rate (g/km) follows a U-shaped curve "
         "with minimum at 60 km/h optimal speed. A stop-go penalty "
         "activates above 40% congestion. Vehicle mix factor of 1.08 "
         "accounts for the Indian urban fleet composition."),
    ]

    for heading, text in sections:
        elements.append(Paragraph(heading, styles["h2"]))
        elements.append(Paragraph(text, styles["body"]))
        elements.append(Spacer(1, 0.2*cm))

    elements.append(PageBreak())


def _footer_section(elements, styles, session_id):
    elements.append(Paragraph(
        "6. Report Information", styles["h1"]
    ))
    elements.append(HRFlowable(
        width="100%", thickness=0.5,
        color=C_GREEN, spaceAfter=6
    ))
    elements.append(Paragraph(
        f"Generated by TrafficAI Research Edition<br/>"
        f"Session: {session_id}<br/>"
        f"Timestamp: {datetime.now().strftime('%d %B %Y %H:%M:%S')}<br/>"
        f"Data Source: TomTom Traffic API<br/>"
        f"Models: RandomForest · XGBoost · IsolationForest<br/>"
        f"For research and academic use.",
        styles["body"]
    ))


# ─────────────────────────────────────────
# MAIN GENERATOR
# ─────────────────────────────────────────
def generate_pdf_report(
    ml_predictions:  dict,
    city_incidents:  dict,
    city_signals:    dict,
    health_data:     dict,
    resilience_data: dict,
    ranked:          list,
    emission_data:   dict,
    nat_summary:     dict,
    incident_risk:   dict,
    session_id:      str  = None,
) -> bytes:
    """
    Generates a complete PDF report and returns it as bytes.

    Parameters
    ----------
    All session data dicts from the main app.

    Returns
    -------
    bytes : PDF file content
    """
    if session_id is None:
        session_id = datetime.now().strftime("SESSION_%Y%m%d_%H%M%S")

    buffer   = io.BytesIO()
    doc      = SimpleDocTemplate(
        buffer,
        pagesize     = A4,
        leftMargin   = 1.5*cm,
        rightMargin  = 1.5*cm,
        topMargin    = 1.5*cm,
        bottomMargin = 1.5*cm,
    )
    styles   = _build_styles()
    elements = []

    # Cover
    _cover_page(
        elements, styles, session_id,
        list(ml_predictions.keys())
    )

    # Executive summary
    _executive_summary(
        elements, styles,
        health_data, resilience_data, nat_summary
    )

    # Per-city sections
    for city, preds in ml_predictions.items():
        classified_incs = (
            incident_risk.get(city, {}).get("classified", [])
        )
        _city_section(
            elements, styles,
            city, preds,
            classified_incs,
            city_signals.get(city, []),
            preds,
        )

    # Resilience
    if resilience_data and ranked:
        _resilience_section(
            elements, styles, resilience_data, ranked
        )

    # Carbon
    if emission_data:
        _carbon_section(elements, styles, emission_data)

    # Methodology
    _methodology_section(elements, styles)

    # Footer
    _footer_section(elements, styles, session_id)

    doc.build(elements)
    return buffer.getvalue()