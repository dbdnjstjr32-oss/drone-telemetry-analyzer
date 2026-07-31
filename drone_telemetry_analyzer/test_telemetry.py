import csv
import json
import os
import tempfile
import unittest
import xml.etree.ElementTree as ET
from typing import List, Dict, Any

try:
    from .parser import load_telemetry, _validate_and_convert_record
    from .analyzer import (
        haversine_distance,
        calculate_total_distance,
        detect_anomalies,
        analyze_metrics,
        aggregate_summaries,
    )
    from .exporter import export_summary
    from .kml_exporter import export_kml, generate_kml_string
    from .dashboard_generator import generate_html_dashboard
    from .main import process_directory
except ImportError:
    from parser import load_telemetry, _validate_and_convert_record
    from analyzer import (
        haversine_distance,
        calculate_total_distance,
        detect_anomalies,
        analyze_metrics,
        aggregate_summaries,
    )
    from exporter import export_summary
    from kml_exporter import export_kml, generate_kml_string
    from dashboard_generator import generate_html_dashboard
    from main import process_directory


class TestParser(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()

        self.sample_records = [
            {
                "timestamp": "2026-07-31T10:00:00Z",
                "latitude": 37.7749,
                "longitude": -122.4194,
                "altitude": 50.0,
                "speed": 8.0,
                "battery": 100.0,
                "pitch": 0.0,
                "roll": 0.0,
                "yaw": 0.0,
                "signal_strength": 90,
            },
            {
                "timestamp": "2026-07-31T10:00:01Z",
                "latitude": 37.7750,
                "longitude": -122.4193,
                "altitude": 51.0,
                "speed": 9.0,
                "battery": 99.5,
                "pitch": 1.0,
                "roll": -1.0,
                "yaw": 10.0,
                "signal_strength": 88,
            },
        ]

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_load_valid_csv(self):
        csv_path = os.path.join(self.temp_dir.name, "test.csv")
        with open(csv_path, mode="w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(self.sample_records[0].keys()))
            writer.writeheader()
            writer.writerows(self.sample_records)

        records = load_telemetry(csv_path)
        self.assertEqual(len(records), 2)
        self.assertIsInstance(records[0]["latitude"], float)
        self.assertIsInstance(records[0]["signal_strength"], int)
        self.assertEqual(records[0]["timestamp"], "2026-07-31T10:00:00Z")

    def test_load_valid_json(self):
        json_path = os.path.join(self.temp_dir.name, "test.json")
        with open(json_path, mode="w", encoding="utf-8") as f:
            json.dump(self.sample_records, f)

        records = load_telemetry(json_path)
        self.assertEqual(len(records), 2)
        self.assertEqual(records[1]["altitude"], 51.0)
        self.assertEqual(records[1]["speed"], 9.0)

    def test_unsupported_file_extension(self):
        txt_path = os.path.join(self.temp_dir.name, "test.invalid")
        with open(txt_path, mode="w", encoding="utf-8") as f:
            f.write("invalid content")

        with self.assertRaises(ValueError):
            load_telemetry(txt_path)

    def test_corrupted_record_skipped(self):
        corrupt_records = [
            self.sample_records[0],
            {
                "timestamp": "2026-07-31T10:00:02Z",
                "longitude": -122.4193,
                "altitude": "non_numeric",
                "speed": 9.0,
                "battery": 99.5,
                "pitch": 1.0,
                "roll": -1.0,
                "yaw": 10.0,
                "signal_strength": 88,
            },
            self.sample_records[1],
        ]
        json_path = os.path.join(self.temp_dir.name, "corrupt.json")
        with open(json_path, mode="w", encoding="utf-8") as f:
            json.dump(corrupt_records, f)

        records = load_telemetry(json_path)
        self.assertEqual(len(records), 2)


class TestAnalyzer(unittest.TestCase):
    def test_haversine_distance(self):
        dist = haversine_distance(37.7749, -122.4194, 34.0522, -118.2437)
        self.assertAlmostEqual(dist, 559.0, delta=15.0)

    def test_calculate_total_distance(self):
        data = [
            {"latitude": 37.7749, "longitude": -122.4194},
            {"latitude": 37.7759, "longitude": -122.4194},
        ]
        dist = calculate_total_distance(data)
        self.assertGreater(dist, 0.10)
        self.assertLess(dist, 0.12)

    def test_anomaly_detection_rules(self):
        data = [
            {
                "timestamp": "2026-07-31T10:00:00Z",
                "latitude": 37.7749,
                "longitude": -122.4194,
                "altitude": 50.0,
                "speed": 35.0,
                "battery": 90.0,
                "pitch": 0.0,
                "roll": 0.0,
                "yaw": 0.0,
                "signal_strength": 90,
            },
            {
                "timestamp": "2026-07-31T10:00:01Z",
                "latitude": 37.7749,
                "longitude": -122.4194,
                "altitude": 50.0,
                "speed": 10.0,
                "battery": 8.0,
                "pitch": 0.0,
                "roll": 0.0,
                "yaw": 0.0,
                "signal_strength": 90,
            },
            {
                "timestamp": "2026-07-31T10:00:02Z",
                "latitude": 37.7749,
                "longitude": -122.4194,
                "altitude": 1.5,
                "speed": 5.0,
                "battery": 80.0,
                "pitch": 0.0,
                "roll": 0.0,
                "yaw": 0.0,
                "signal_strength": 90,
            },
            {
                "timestamp": "2026-07-31T10:00:03Z",
                "latitude": 37.7749,
                "longitude": -122.4194,
                "altitude": 50.0,
                "speed": 5.0,
                "battery": 80.0,
                "pitch": 0.0,
                "roll": 0.0,
                "yaw": 0.0,
                "signal_strength": 15,
            },
        ]

        anomalies = detect_anomalies(data)
        self.assertEqual(len(anomalies), 4)

        rules_found = [a["rule"] for a in anomalies]
        self.assertIn("Speed Spike", rules_found)
        self.assertIn("Low Battery", rules_found)
        self.assertIn("Ground Proximity Warning", rules_found)
        self.assertIn("Weak Signal", rules_found)

    def test_analyze_metrics_summary(self):
        data = [
            {
                "timestamp": "2026-07-31T10:00:00Z",
                "latitude": 37.7749,
                "longitude": -122.4194,
                "altitude": 10.0,
                "speed": 5.0,
                "battery": 100.0,
                "pitch": 0.0,
                "roll": 0.0,
                "yaw": 0.0,
                "signal_strength": 90,
            },
            {
                "timestamp": "2026-07-31T10:00:10Z",
                "latitude": 37.7750,
                "longitude": -122.4194,
                "altitude": 20.0,
                "speed": 15.0,
                "battery": 95.0,
                "pitch": 0.0,
                "roll": 0.0,
                "yaw": 0.0,
                "signal_strength": 90,
            },
        ]
        summary = analyze_metrics(data)
        self.assertEqual(summary["record_count"], 2)
        self.assertEqual(summary["duration_seconds"], 10.0)
        self.assertEqual(summary["speed_m_s"]["max"], 15.0)
        self.assertEqual(summary["speed_m_s"]["avg"], 10.0)

    def test_aggregate_summaries(self):
        s1 = {
            "total_distance_km": 1.5,
            "duration_seconds": 100.0,
            "speed_m_s": {"max": 25.0, "avg": 10.0},
            "anomalies": [{"rule": "Speed Spike", "severity": "CRITICAL"}],
        }
        s2 = {
            "total_distance_km": 2.5,
            "duration_seconds": 200.0,
            "speed_m_s": {"max": 35.0, "avg": 12.0},
            "anomalies": [{"rule": "Low Battery", "severity": "CRITICAL"}],
        }
        fleet = aggregate_summaries([s1, s2])
        self.assertEqual(fleet["total_flights"], 2)
        self.assertEqual(fleet["total_distance_km"], 4.0)
        self.assertEqual(fleet["total_duration_seconds"], 300.0)
        self.assertEqual(fleet["fleet_max_speed_m_s"], 35.0)
        self.assertEqual(fleet["total_anomalies"], 2)
        self.assertEqual(fleet["anomalies_by_severity"]["CRITICAL"], 2)


class TestExporters(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.sample_data = [
            {
                "timestamp": "2026-07-31T10:00:00Z",
                "latitude": 37.7749,
                "longitude": -122.4194,
                "altitude": 50.0,
                "speed": 8.0,
                "battery": 100.0,
                "pitch": 0.0,
                "roll": 0.0,
                "yaw": 0.0,
                "signal_strength": 90,
            },
            {
                "timestamp": "2026-07-31T10:00:10Z",
                "latitude": 37.7750,
                "longitude": -122.4193,
                "altitude": 55.0,
                "speed": 9.0,
                "battery": 95.0,
                "pitch": 0.0,
                "roll": 0.0,
                "yaw": 0.0,
                "signal_strength": 90,
            },
        ]
        self.summary = analyze_metrics(self.sample_data)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_export_json(self):
        out_path = os.path.join(self.temp_dir.name, "out.json")
        export_summary(self.summary, out_path)
        self.assertTrue(os.path.exists(out_path))

        with open(out_path, mode="r", encoding="utf-8") as f:
            loaded = json.load(f)
            self.assertEqual(loaded["record_count"], 2)

    def test_export_txt(self):
        out_path = os.path.join(self.temp_dir.name, "out.txt")
        export_summary(self.summary, out_path)
        self.assertTrue(os.path.exists(out_path))

        with open(out_path, mode="r", encoding="utf-8") as f:
            content = f.read()
            self.assertIn("DRONE TELEMETRY ANALYSIS REPORT", content)

    def test_export_csv(self):
        out_path = os.path.join(self.temp_dir.name, "out.csv")
        export_summary(self.summary, out_path)
        self.assertTrue(os.path.exists(out_path))

        with open(out_path, mode="r", encoding="utf-8") as f:
            reader = csv.reader(f)
            rows = list(reader)
            self.assertGreater(len(rows), 3)

    def test_export_kml(self):
        kml_path = os.path.join(self.temp_dir.name, "flight.kml")
        export_kml(self.sample_data, kml_path)
        self.assertTrue(os.path.exists(kml_path))

        with open(kml_path, mode="r", encoding="utf-8") as f:
            xml_content = f.read()

        root = ET.fromstring(xml_content)
        self.assertIn("kml", root.tag)
        self.assertIn("Launch Point", xml_content)
        self.assertIn("Landing Point", xml_content)
        self.assertIn("LineString", xml_content)

    def test_html_dashboard_export(self):
        html_path = os.path.join(self.temp_dir.name, "dashboard.html")
        export_summary(self.summary, html_path, raw_data=self.sample_data)
        self.assertTrue(os.path.exists(html_path))

        with open(html_path, mode="r", encoding="utf-8") as f:
            content = f.read()

        self.assertIn("<!DOCTYPE html>", content)
        self.assertIn('id="map"', content)
        self.assertIn('id="speedAltChart"', content)
        self.assertIn('id="batteryChart"', content)

    def test_batch_processing_and_aggregation(self):
        batch_dir = tempfile.TemporaryDirectory()
        try:
            file1 = os.path.join(batch_dir.name, "flight1.json")
            file2 = os.path.join(batch_dir.name, "flight2.csv")

            with open(file1, mode="w", encoding="utf-8") as f:
                json.dump(self.sample_data, f)

            with open(file2, mode="w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=list(self.sample_data[0].keys()))
                writer.writeheader()
                writer.writerows(self.sample_data)

            summaries = process_directory(batch_dir.name)
            self.assertEqual(len(summaries), 2)

            fleet = aggregate_summaries(summaries)
            self.assertEqual(fleet["total_flights"], 2)
            self.assertGreater(fleet["total_distance_km"], 0.0)
            self.assertEqual(fleet["fleet_max_speed_m_s"], 9.0)
        finally:
            batch_dir.cleanup()


if __name__ == "__main__":
    unittest.main()
