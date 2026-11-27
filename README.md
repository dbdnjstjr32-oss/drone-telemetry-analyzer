# Drone Telemetry Log Analyzer CLI Tool

A lightweight, robust Command Line Interface (CLI) tool for parsing, analyzing, and detecting safety anomalies in drone flight telemetry logs (`CSV` and `JSON` formats). It calculates key flight metrics, detects real-time flight anomalies, and exports comprehensive summary reports alongside 3D geospatial `.kml` trajectories for visualization in Google Earth.

<div align="center">

<img src="docs/media/demo.gif" alt="Drone Telemetry Analyzer CLI 실행 및 HTML 대시보드 데모" width="100%" />

<table>
  <tr>
    <td align="center" width="50%">
      <img src="docs/media/cli_output.png" alt="CLI 비행 지표 및 이상 징후 분석 출력" width="100%" /><br/>
      <sub><b>CLI 비행 지표 · 이상 징후(속도 급등/저전압) 탐지</b></sub>
    </td>
    <td align="center" width="50%">
      <img src="docs/media/dashboard.png" alt="인터랙티브 Leaflet 궤적 및 Chart.js 대시보드" width="100%" /><br/>
      <sub><b>자동 생성 인터랙티브 지도 궤적 & 속도/고도 차트</b></sub>
    </td>
  </tr>
</table>

</div>

---

## 🚀 Key Features

* **Multi-Format Ingestion**: Supports `.csv` and `.json` telemetry log files with field validation and malformed record tolerance.
* **Geospatial Distance Calculation**: Uses the Haversine formula to accurately calculate total cumulative flight distance in kilometers based on 3D GPS coordinates.
* **Comprehensive Flight Metrics**:
  * **Duration**: Total flight time in seconds.
  * **Speed**: Maximum and average speeds ($m/s$).
  * **Altitude**: Maximum, minimum, and average altitudes ($m$).
  * **Battery**: Starting and ending battery percentages ($\%$).
* **Automated Anomaly Detector**:
  * **Speed Spike**: Speed $> 30.0\,\text{m/s}$ (`CRITICAL`).
  * **Low Battery**: Battery $< 15.0\%$ (`WARNING` / `CRITICAL`).
  * **Ground Proximity Warning**: Altitude $< 2.0\,\text{m}$ while speed $> 1.0\,\text{m/s}$ (`CRITICAL`).
  * **Weak Signal**: Signal strength $< 20\%$ (`WARNING`).
* **Multi-Format Exporter**:
  * Output summary reports in `.json`, `.txt`, and `.csv`.
  * Export 3D flight paths to `.kml` with Launch Point and Landing Point placemarks for GIS / Google Earth visualization.

---

## 📦 Installation

Clone the repository and install locally in editable mode:

```bash
# Navigate to project root directory
cd path/to/drone_telemetry_analyzer

# Install in editable mode
pip install -e .
```

After installation, the global command `drone-analyzer` will be available in your terminal.

---

## 💻 CLI Usage & Commands

### Basic Command Syntax

```bash
drone-analyzer -f <path_to_telemetry_file> [-e <export_path>] [--kml <kml_export_path>]
```

### Options

| Option | Short | Description |
| :--- | :--- | :--- |
| `--file` | `-f` | **(Required)** Path to telemetry log file (`.csv` or `.json`). |
| `--export` | `-e` | **(Optional)** Path to export summary report (`.json`, `.txt`, `.csv`, `.kml`). |
| `--kml` | | **(Optional)** Path to export 3D KML trajectory file (`.kml`). |
| `--help` | `-h` | Show help message and exit. |

---

## 💡 Quick Start & Examples

### 1. Generate Sample Datasets

Run the synthetic telemetry log generator script:

```bash
python drone_telemetry_analyzer/generate_sample_logs.py
```

This creates `sample_flight.csv` and `sample_flight.json` with 100 log entries containing realistic flight data and synthetic anomalies.

### 2. Analyze CSV Telemetry & Export JSON Report

```bash
drone-analyzer -f drone_telemetry_analyzer/sample_flight.csv -e summary.json
```

### 3. Analyze JSON Telemetry & Export Text Report

```bash
drone-analyzer -f drone_telemetry_analyzer/sample_flight.json -e report.txt
```

### 4. Export KML Trajectory for Google Earth

```bash
drone-analyzer -f drone_telemetry_analyzer/sample_flight.csv --kml flight_path.kml
```

or directly via `-e`:

```bash
drone-analyzer -f drone_telemetry_analyzer/sample_flight.csv -e flight_path.kml
```

---

## 🧪 Running Unit Tests

Run the comprehensive unit test suite covering parsing, metric calculations, anomaly detection rules, and exporters:

```bash
python -m unittest drone_telemetry_analyzer/test_telemetry.py
```

---

## 🛠️ Project Architecture

```
.
├── pyproject.toml
├── README.md
└── drone_telemetry_analyzer/
    ├── __init__.py
    ├── main.py
    ├── parser.py
    ├── analyzer.py
    ├── exporter.py
    ├── kml_exporter.py
    ├── generate_sample_logs.py
    ├── test_telemetry.py
    ├── sample_flight.csv
    └── sample_flight.json
```
