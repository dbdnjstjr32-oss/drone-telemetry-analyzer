import csv
import json
import os
import random
from datetime import datetime, timedelta, timezone
from typing import List, Dict, Any


def generate_telemetry_data(num_records: int = 100) -> List[Dict[str, Any]]:
    """
    Generate synthetic drone telemetry data with 100 records and inserted anomalies.
    """
    base_time = datetime(2026, 7, 31, 10, 0, 0, tzinfo=timezone.utc)
    base_lat = 37.7749
    base_lon = -122.4194
    records: List[Dict[str, Any]] = []

    current_battery = 100.0

    for i in range(num_records):
        timestamp = (base_time + timedelta(seconds=i)).isoformat()
        
        # Gradual trajectory shift
        lat = round(base_lat + (i * 0.00005) + random.uniform(-0.00001, 0.00001), 6)
        lon = round(base_lon + (i * 0.00005) + random.uniform(-0.00001, 0.00001), 6)
        altitude = round(50.0 + random.uniform(-1.5, 1.5), 2)
        speed = round(8.0 + random.uniform(-0.8, 0.8), 2)
        
        # Battery decreases slightly each second
        current_battery = max(0.0, round(current_battery - 0.25, 2))
        battery = current_battery
        
        pitch = round(random.uniform(-4.0, 4.0), 2)
        roll = round(random.uniform(-4.0, 4.0), 2)
        yaw = round((i * 3.6) % 360.0, 2)
        signal_strength = int(random.randint(85, 100))

        # Insert Anomaly 1: Extreme speed spike at step 35
        if i == 35:
            speed = 95.5

        # Insert Anomaly 2: Rapid battery drop below 10% at step 75
        if i == 75:
            battery = 7.2
            current_battery = 7.2

        # Insert Anomaly 3: Critical low altitude at step 90
        if i == 90:
            altitude = 0.8

        record = {
            "timestamp": timestamp,
            "latitude": lat,
            "longitude": lon,
            "altitude": altitude,
            "speed": speed,
            "battery": battery,
            "pitch": pitch,
            "roll": roll,
            "yaw": yaw,
            "signal_strength": signal_strength,
        }
        records.append(record)

    return records


def save_csv(data: List[Dict[str, Any]], filepath: str) -> None:
    if not data:
        return
    fieldnames = list(data[0].keys())
    with open(filepath, mode="w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(data)


def save_json(data: List[Dict[str, Any]], filepath: str) -> None:
    with open(filepath, mode="w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def main() -> None:
    output_dir = os.path.dirname(os.path.abspath(__file__))
    csv_path = os.path.join(output_dir, "sample_flight.csv")
    json_path = os.path.join(output_dir, "sample_flight.json")

    telemetry_data = generate_telemetry_data(100)
    save_csv(telemetry_data, csv_path)
    save_json(telemetry_data, json_path)

    print(f"[Success] Generated {len(telemetry_data)} records:")
    print(f"  - CSV:  {csv_path}")
    print(f"  - JSON: {json_path}")


if __name__ == "__main__":
    main()
