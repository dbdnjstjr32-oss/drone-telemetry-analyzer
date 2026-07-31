import math
from datetime import datetime
from typing import List, Dict, Any


def haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """
    Calculate the great circle distance between two points on the earth in kilometers.
    """
    R = 6371.0  # Earth's radius in kilometers
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lon2 - lon1)

    a = (
        math.sin(delta_phi / 2.0) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2.0) ** 2
    )
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
    return R * c


def calculate_total_distance(data: List[Dict[str, Any]]) -> float:
    """
    Compute cumulative flight distance in kilometers based on latitude and longitude coordinates.

    :param data: List of telemetry record dictionaries.
    :return: Cumulative distance in kilometers.
    """
    if len(data) < 2:
        return 0.0
    
    total_dist = 0.0
    for i in range(len(data) - 1):
        lat1, lon1 = data[i]["latitude"], data[i]["longitude"]
        lat2, lon2 = data[i + 1]["latitude"], data[i + 1]["longitude"]
        total_dist += haversine_distance(lat1, lon1, lat2, lon2)
        
    return round(total_dist, 4)


def detect_anomalies(data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Flag anomalous telemetry records based on defined safety and operational thresholds.
    """
    anomalies: List[Dict[str, Any]] = []

    for r in data:
        timestamp = r["timestamp"]
        speed = r["speed"]
        battery = r["battery"]
        altitude = r["altitude"]
        signal = r["signal_strength"]

        # Rule 1: Speed Spike
        if speed > 30.0:
            anomalies.append({
                "timestamp": timestamp,
                "rule": "Speed Spike",
                "value": speed,
                "severity": "CRITICAL",
            })

        # Rule 2: Low Battery
        if battery < 15.0:
            severity = "CRITICAL" if battery < 10.0 else "WARNING"
            anomalies.append({
                "timestamp": timestamp,
                "rule": "Low Battery",
                "value": battery,
                "severity": severity,
            })

        # Rule 3: Ground Proximity Warning
        if altitude < 2.0 and speed > 1.0:
            anomalies.append({
                "timestamp": timestamp,
                "rule": "Ground Proximity Warning",
                "value": altitude,
                "severity": "CRITICAL",
            })

        # Rule 4: Weak Signal
        if signal < 20:
            anomalies.append({
                "timestamp": timestamp,
                "rule": "Weak Signal",
                "value": signal,
                "severity": "WARNING",
            })

    return anomalies


def analyze_metrics(data: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Calculate summary flight metrics and detect anomalies from raw telemetry data.
    """
    if not data:
        return {
            "record_count": 0,
            "duration_seconds": 0.0,
            "total_distance_km": 0.0,
            "speed_m_s": {"max": 0.0, "avg": 0.0},
            "altitude_m": {"max": 0.0, "min": 0.0, "avg": 0.0},
            "battery_pct": {"start": 0.0, "end": 0.0},
            "anomalies_count": 0,
            "anomalies": [],
        }

    start_time_str = data[0]["timestamp"]
    end_time_str = data[-1]["timestamp"]

    try:
        start_dt = datetime.fromisoformat(start_time_str.replace("Z", "+00:00"))
        end_dt = datetime.fromisoformat(end_time_str.replace("Z", "+00:00"))
        duration_seconds = (end_dt - start_dt).total_seconds()
    except Exception:
        duration_seconds = float(len(data) - 1)

    speeds = [r["speed"] for r in data]
    altitudes = [r["altitude"] for r in data]
    batteries = [r["battery"] for r in data]

    max_speed = max(speeds)
    avg_speed = sum(speeds) / len(speeds)

    max_altitude = max(altitudes)
    min_altitude = min(altitudes)
    avg_altitude = sum(altitudes) / len(altitudes)

    start_battery = batteries[0]
    end_battery = batteries[-1]

    total_dist_km = calculate_total_distance(data)
    anomalies = detect_anomalies(data)

    return {
        "record_count": len(data),
        "start_time": start_time_str,
        "end_time": end_time_str,
        "duration_seconds": round(duration_seconds, 2),
        "total_distance_km": round(total_dist_km, 4),
        "speed_m_s": {
            "max": round(max_speed, 2),
            "avg": round(avg_speed, 2),
        },
        "altitude_m": {
            "max": round(max_altitude, 2),
            "min": round(min_altitude, 2),
            "avg": round(avg_altitude, 2),
        },
        "battery_pct": {
            "start": round(start_battery, 2),
            "end": round(end_battery, 2),
        },
        "anomalies_count": len(anomalies),
        "anomalies": anomalies,
    }


def aggregate_summaries(summary_list: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Compute fleet-level aggregate statistics across multiple flight log summaries.

    :param summary_list: List of summary metrics dictionaries.
    :return: Fleet-level aggregated summary dictionary.
    """
    if not summary_list:
        return {
            "total_flights": 0,
            "total_distance_km": 0.0,
            "total_duration_seconds": 0.0,
            "fleet_max_speed_m_s": 0.0,
            "fleet_avg_speed_m_s": 0.0,
            "total_anomalies": 0,
            "anomalies_by_severity": {"CRITICAL": 0, "WARNING": 0},
            "anomalies_by_rule": {},
            "flight_summaries": [],
        }

    total_flights = len(summary_list)
    total_distance = sum(s.get("total_distance_km", 0.0) for s in summary_list)
    total_duration = sum(s.get("duration_seconds", 0.0) for s in summary_list)

    fleet_max_speed = max([s.get("speed_m_s", {}).get("max", 0.0) for s in summary_list] or [0.0])
    
    avg_speeds = [s.get("speed_m_s", {}).get("avg", 0.0) for s in summary_list if "speed_m_s" in s]
    fleet_avg_speed = sum(avg_speeds) / len(avg_speeds) if avg_speeds else 0.0

    total_anomalies = 0
    severity_counts = {"CRITICAL": 0, "WARNING": 0}
    rule_counts: Dict[str, int] = {}

    for s in summary_list:
        for a in s.get("anomalies", []):
            total_anomalies += 1
            sev = a.get("severity", "WARNING")
            severity_counts[sev] = severity_counts.get(sev, 0) + 1

            rule = a.get("rule", "Unknown")
            rule_counts[rule] = rule_counts.get(rule, 0) + 1

    return {
        "total_flights": total_flights,
        "total_distance_km": round(total_distance, 4),
        "total_duration_seconds": round(total_duration, 2),
        "fleet_max_speed_m_s": round(fleet_max_speed, 2),
        "fleet_avg_speed_m_s": round(fleet_avg_speed, 2),
        "total_anomalies": total_anomalies,
        "anomalies_by_severity": severity_counts,
        "anomalies_by_rule": rule_counts,
        "flight_summaries": summary_list,
    }
