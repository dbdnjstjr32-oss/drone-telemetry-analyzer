import csv
import json
import os
from typing import Dict, Any, List, Optional

try:
    from .kml_exporter import export_kml
    from .dashboard_generator import generate_html_dashboard
except ImportError:
    from kml_exporter import export_kml
    from dashboard_generator import generate_html_dashboard


def export_to_json(summary: Dict[str, Any], export_path: str) -> None:
    """Export summary dictionary as formatted JSON."""
    summary_copy = {k: v for k, v in summary.items() if k != "raw_data"}
    with open(export_path, mode="w", encoding="utf-8") as f:
        json.dump(summary_copy, f, indent=2)


def export_to_text(summary: Dict[str, Any], export_path: str) -> None:
    """Export summary dictionary as a human-readable text report."""
    lines = [
        "==================================================",
        "        DRONE TELEMETRY ANALYSIS REPORT           ",
        "==================================================",
        f"Record Count:       {summary.get('record_count', 0)}",
        f"Start Time:         {summary.get('start_time', 'N/A')}",
        f"End Time:           {summary.get('end_time', 'N/A')}",
        f"Duration (sec):     {summary.get('duration_seconds', 0.0)}",
        f"Total Distance:     {summary.get('total_distance_km', 0.0)} km",
        "",
        "--- SPEED METRICS ---",
        f"Max Speed:          {summary.get('speed_m_s', {}).get('max', 0.0)} m/s",
        f"Avg Speed:          {summary.get('speed_m_s', {}).get('avg', 0.0)} m/s",
        "",
        "--- ALTITUDE METRICS ---",
        f"Max Altitude:       {summary.get('altitude_m', {}).get('max', 0.0)} m",
        f"Min Altitude:       {summary.get('altitude_m', {}).get('min', 0.0)} m",
        f"Avg Altitude:       {summary.get('altitude_m', {}).get('avg', 0.0)} m",
        "",
        "--- BATTERY METRICS ---",
        f"Start Battery:      {summary.get('battery_pct', {}).get('start', 0.0)}%",
        f"End Battery:        {summary.get('battery_pct', {}).get('end', 0.0)}%",
        "",
        f"--- DETECTED ANOMALIES ({summary.get('anomalies_count', 0)}) ---",
    ]

    anomalies = summary.get("anomalies", [])
    if not anomalies:
        lines.append("No anomalies detected.")
    else:
        for idx, item in enumerate(anomalies, start=1):
            lines.append(
                f"{idx:02d}. [{item['severity']}] {item['timestamp']} - {item['rule']}: {item['value']}"
            )

    lines.append("==================================================")

    with open(export_path, mode="w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def export_to_csv(summary: Dict[str, Any], export_path: str) -> None:
    """Export summary dictionary as a structured CSV report."""
    rows = [
        ["Category", "Metric", "Value"],
        ["General", "Record Count", summary.get("record_count", 0)],
        ["General", "Start Time", summary.get("start_time", "")],
        ["General", "End Time", summary.get("end_time", "")],
        ["General", "Duration (s)", summary.get("duration_seconds", 0.0)],
        ["General", "Total Distance (km)", summary.get("total_distance_km", 0.0)],
        ["Speed", "Max Speed (m/s)", summary.get("speed_m_s", {}).get("max", 0.0)],
        ["Speed", "Avg Speed (m/s)", summary.get("speed_m_s", {}).get("avg", 0.0)],
        ["Altitude", "Max Altitude (m)", summary.get("altitude_m", {}).get("max", 0.0)],
        ["Altitude", "Min Altitude (m)", summary.get("altitude_m", {}).get("min", 0.0)],
        ["Altitude", "Avg Altitude (m)", summary.get("altitude_m", {}).get("avg", 0.0)],
        ["Battery", "Start Battery (%)", summary.get("battery_pct", {}).get("start", 0.0)],
        ["Battery", "End Battery (%)", summary.get("battery_pct", {}).get("end", 0.0)],
        ["Anomalies", "Total Anomalies", summary.get("anomalies_count", 0)],
    ]

    anomalies = summary.get("anomalies", [])
    for idx, item in enumerate(anomalies, start=1):
        rows.append([
            "Anomaly Record",
            f"#{idx} [{item['severity']}] {item['rule']} @ {item['timestamp']}",
            item['value']
        ])

    with open(export_path, mode="w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerows(rows)


def export_summary(
    summary: Dict[str, Any],
    export_path: str,
    raw_data: Optional[List[Dict[str, Any]]] = None,
) -> None:
    """
    Export summary telemetry data or flight trajectory/dashboard to destination path based on extension.
    """
    ext = os.path.splitext(export_path)[1].lower()

    if ext in [".html", ".htm"]:
        data = raw_data or summary.get("raw_data", [])
        if not data:
            raise ValueError("HTML dashboard export requires raw telemetry data records.")
        generate_html_dashboard(data, summary, export_path)
    elif ext == ".kml":
        data = raw_data or summary.get("raw_data", [])
        if not data:
            raise ValueError("KML export requires raw telemetry data records.")
        export_kml(data, export_path)
    elif ext == ".json":
        export_to_json(summary, export_path)
    elif ext in [".txt", ".log"]:
        export_to_text(summary, export_path)
    elif ext == ".csv":
        export_to_csv(summary, export_path)
    else:
        export_to_json(summary, export_path)
