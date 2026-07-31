import argparse
import os
import sys
from typing import Dict, Any, List

try:
    from .parser import load_telemetry
    from .analyzer import analyze_metrics, aggregate_summaries
    from .exporter import export_summary
    from .kml_exporter import export_kml
    from .dashboard_generator import generate_html_dashboard
except ImportError:
    from parser import load_telemetry
    from analyzer import analyze_metrics, aggregate_summaries
    from exporter import export_summary
    from kml_exporter import export_kml
    from dashboard_generator import generate_html_dashboard


def print_dashboard(summary: Dict[str, Any]) -> None:
    """
    Print formatted telemetry analysis summary and anomaly dashboard to CLI.

    :param summary: Summary metrics and anomaly dictionary.
    """
    print("==================================================")
    print("     DRONE TELEMETRY LOG ANALYSIS DASHBOARD       ")
    print("==================================================")
    print(f" Total Log Records: {summary.get('record_count', 0)}")
    print(f" Start Time:        {summary.get('start_time', 'N/A')}")
    print(f" End Time:          {summary.get('end_time', 'N/A')}")
    print(f" Flight Duration:   {summary.get('duration_seconds', 0.0)} seconds")
    print(f" Total Distance:    {summary.get('total_distance_km', 0.0)} km")
    print("--------------------------------------------------")
    print(" [SPEED METRICS]")
    speed = summary.get("speed_m_s", {})
    print(f"   Max Speed:       {speed.get('max', 0.0)} m/s")
    print(f"   Avg Speed:       {speed.get('avg', 0.0)} m/s")
    print("--------------------------------------------------")
    print(" [ALTITUDE METRICS]")
    alt = summary.get("altitude_m", {})
    print(f"   Max Altitude:    {alt.get('max', 0.0)} m")
    print(f"   Min Altitude:    {alt.get('min', 0.0)} m")
    print(f"   Avg Altitude:    {alt.get('avg', 0.0)} m")
    print("--------------------------------------------------")
    print(" [BATTERY METRICS]")
    bat = summary.get("battery_pct", {})
    print(f"   Start Battery:   {bat.get('start', 0.0)}%")
    print(f"   End Battery:     {bat.get('end', 0.0)}%")
    print("--------------------------------------------------")
    anomalies = summary.get("anomalies", [])
    print(f" [DETECTED ANOMALIES]: {len(anomalies)}")
    if not anomalies:
        print("   No anomalies detected.")
    else:
        for idx, a in enumerate(anomalies, start=1):
            print(f"   #{idx:02d} [{a['severity']}] {a['timestamp']} - {a['rule']}: {a['value']}")
    print("==================================================")


def print_fleet_dashboard(fleet: Dict[str, Any]) -> None:
    """
    Print aggregate fleet dashboard metrics to CLI.
    """
    print("==================================================")
    print("       FLEET TELEMETRY AGGREGATE DASHBOARD       ")
    print("==================================================")
    print(f" Total Flights Processed: {fleet.get('total_flights', 0)}")
    print(f" Fleet Total Distance:    {fleet.get('total_distance_km', 0.0)} km")
    print(f" Fleet Total Duration:    {fleet.get('total_duration_seconds', 0.0)} seconds")
    print(f" Fleet Max Speed:         {fleet.get('fleet_max_speed_m_s', 0.0)} m/s")
    print(f" Fleet Avg Speed:         {fleet.get('fleet_avg_speed_m_s', 0.0)} m/s")
    print("--------------------------------------------------")
    sev = fleet.get("anomalies_by_severity", {})
    print(f" Fleet Total Anomalies:   {fleet.get('total_anomalies', 0)}")
    print(f"   - CRITICAL: {sev.get('CRITICAL', 0)}")
    print(f"   - WARNING:  {sev.get('WARNING', 0)}")
    rules = fleet.get("anomalies_by_rule", {})
    if rules:
        print(" Anomalies Breakdown by Rule:")
        for r, count in rules.items():
            print(f"   - {r}: {count}")
    print("==================================================")


def process_directory(dir_path: str) -> List[Dict[str, Any]]:
    """
    Scan a directory for .csv and .json telemetry logs and parse each file.
    """
    if not os.path.exists(dir_path) or not os.path.isdir(dir_path):
        raise ValueError(f"Specified target directory path does not exist: {dir_path}")

    log_files: List[str] = []
    for fname in os.listdir(dir_path):
        fpath = os.path.join(dir_path, fname)
        if os.path.isfile(fpath) and fname.lower().endswith((".csv", ".json")):
            # Ignore summary output JSON files if re-scanning
            if not fname.lower().startswith("summary") and not fname.lower().startswith("fleet"):
                log_files.append(fpath)

    if not log_files:
        print(f"Warning: No valid telemetry log files (.csv/.json) found in '{dir_path}'.")
        return []

    print(f"[Info] Batch processing {len(log_files)} telemetry log files from: {dir_path}")
    summaries = []
    for fpath in log_files:
        try:
            data = load_telemetry(fpath)
            summary = analyze_metrics(data)
            summary["file_path"] = fpath
            summaries.append(summary)
            print(f"  [+] Processed: {os.path.basename(fpath)} ({len(data)} records)")
        except Exception as err:
            print(f"  [!] Skipping corrupt file {os.path.basename(fpath)}: {err}", file=sys.stderr)

    return summaries


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Drone Telemetry Log Analyzer CLI Tool - Analyzes drone telemetry logs from CSV/JSON files."
    )
    parser.add_argument(
        "-f",
        "--file",
        type=str,
        default=None,
        help="Path to a single telemetry log file (CSV or JSON format).",
    )
    parser.add_argument(
        "--dir",
        type=str,
        default=None,
        help="Path to a directory containing telemetry log files for batch processing.",
    )
    parser.add_argument(
        "-e",
        "--export",
        type=str,
        default=None,
        help="Path to export summary output file (.json, .txt, .csv, .kml, or .html).",
    )
    parser.add_argument(
        "--kml",
        type=str,
        default=None,
        help="Path to export KML flight trajectory file.",
    )
    parser.add_argument(
        "-d",
        "--dashboard",
        type=str,
        default=None,
        help="Path to export interactive HTML dashboard.",
    )

    args = parser.parse_args()

    if not args.file and not args.dir:
        parser.error("At least one of --file (-f) or --dir must be specified.")

    try:
        # Directory Batch Processing
        if args.dir:
            summaries = process_directory(args.dir)
            fleet_summary = aggregate_summaries(summaries)
            print_fleet_dashboard(fleet_summary)

            if args.export:
                export_summary(fleet_summary, args.export)
                print(f"\n[Success] Fleet aggregate summary exported to: {args.export}")
            return

        # Single File Processing
        if not os.path.exists(args.file):
            print(f"Error: Telemetry file '{args.file}' does not exist.", file=sys.stderr)
            sys.exit(1)

        if not os.path.isfile(args.file):
            print(f"Error: Target path '{args.file}' is not a valid file.", file=sys.stderr)
            sys.exit(1)

        data = load_telemetry(args.file)
        summary = analyze_metrics(data)
        print_dashboard(summary)

        if args.export:
            export_summary(summary, args.export, raw_data=data)
            print(f"\n[Success] Export saved to: {args.export}")

        if args.kml:
            export_kml(data, args.kml)
            print(f"[Success] KML trajectory saved to: {args.kml}")

        if args.dashboard:
            generate_html_dashboard(data, summary, args.dashboard)
            print(f"[Success] HTML Dashboard saved to: {args.dashboard}")

    except Exception as err:
        print(f"Error during execution: {err}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
