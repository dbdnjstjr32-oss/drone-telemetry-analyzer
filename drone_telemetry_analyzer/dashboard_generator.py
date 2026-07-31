import json
from typing import List, Dict, Any


def generate_html_dashboard(
    data: List[Dict[str, Any]],
    summary: Dict[str, Any],
    html_path: str
) -> None:
    """
    Generate a standalone, responsive, interactive HTML telemetry dashboard.
    Features Leaflet.js map, Chart.js time-series charts, and stat cards.

    :param data: Raw telemetry record dictionaries.
    :param summary: Summary metrics and anomaly dictionary.
    :param html_path: Destination HTML file path.
    """
    if not data:
        raise ValueError("Cannot generate HTML dashboard: Telemetry dataset is empty.")

    # Prepare JS arrays
    timestamps = [r["timestamp"] for r in data]
    altitudes = [r["altitude"] for r in data]
    speeds = [r["speed"] for r in data]
    batteries = [r["battery"] for r in data]
    coords = [[r["latitude"], r["longitude"]] for r in data]

    launch_coord = coords[0]
    landing_coord = coords[-1]

    # Map timestamps to coordinates for anomaly markers
    ts_to_coord = {r["timestamp"]: [r["latitude"], r["longitude"]] for r in data}
    
    anomalies_js = []
    for a in summary.get("anomalies", []):
        ts = a["timestamp"]
        if ts in ts_to_coord:
            anomalies_js.append({
                "lat": ts_to_coord[ts][0],
                "lon": ts_to_coord[ts][1],
                "rule": a["rule"],
                "value": a["value"],
                "timestamp": ts,
                "severity": a["severity"],
            })

    speed_max = summary.get("speed_m_s", {}).get("max", 0.0)
    alt_max = summary.get("altitude_m", {}).get("max", 0.0)
    battery_end = summary.get("battery_pct", {}).get("end", 0.0)
    anomalies_count = summary.get("anomalies_count", 0)
    duration_sec = summary.get("duration_seconds", 0.0)
    record_count = summary.get("record_count", 0)
    total_dist = summary.get("total_distance_km", 0.0)

    anomalies_html = "".join([
        f'<div class="anomaly-item"><div><span class="badge badge-{"critical" if a["severity"]=="CRITICAL" else "warning"}">{a["severity"]}</span> <strong>{a["rule"]}</strong> ({a["value"]})</div><div style="color: #94a3b8; font-size: 0.8rem;">{a["timestamp"]}</div></div>'
        for a in summary.get("anomalies", [])
    ]) if summary.get("anomalies") else '<div style="padding: 16px; color: #94a3b8;">No anomalies detected during flight.</div>'

    anomaly_color = "#f87171" if anomalies_count > 0 else "#34d399"

    html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Drone Telemetry Interactive Dashboard</title>
  <!-- Google Fonts: Inter -->
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;600;700&display=swap" rel="stylesheet">
  <!-- Leaflet CSS -->
  <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" />
  <!-- Leaflet JS -->
  <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
  <!-- Chart.js -->
  <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
  <style>
    * {{
      box-sizing: border-box;
      margin: 0;
      padding: 0;
    }}
    body {{
      font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
      background-color: #0f172a;
      color: #f8fafc;
      padding: 24px;
      line-height: 1.5;
    }}
    .header {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 24px;
      padding-bottom: 16px;
      border-bottom: 1px solid #334155;
    }}
    .header h1 {{
      font-size: 1.75rem;
      font-weight: 700;
      background: linear-gradient(135deg, #38bdf8, #818cf8);
      -webkit-background-clip: text;
      -webkit-text-fill-color: transparent;
    }}
    .header .subtitle {{
      color: #94a3b8;
      font-size: 0.875rem;
    }}
    .stats-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
      gap: 16px;
      margin-bottom: 24px;
    }}
    .stat-card {{
      background: #1e293b;
      border: 1px solid #334155;
      border-radius: 12px;
      padding: 20px;
      box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.3);
      transition: transform 0.2s ease, border-color 0.2s ease;
    }}
    .stat-card:hover {{
      transform: translateY(-2px);
      border-color: #38bdf8;
    }}
    .stat-card .label {{
      font-size: 0.8rem;
      text-transform: uppercase;
      letter-spacing: 0.05em;
      color: #94a3b8;
      margin-bottom: 8px;
    }}
    .stat-card .value {{
      font-size: 1.8rem;
      font-weight: 700;
      color: #f8fafc;
    }}
    .stat-card .unit {{
      font-size: 0.9rem;
      color: #64748b;
      font-weight: 400;
    }}
    .main-grid {{
      display: grid;
      grid-template-columns: 1fr;
      gap: 24px;
    }}
    @media (min-width: 1024px) {{
      .main-grid {{
        grid-template-columns: 1fr 1fr;
      }}
    }}
    .card {{
      background: #1e293b;
      border: 1px solid #334155;
      border-radius: 12px;
      padding: 20px;
      box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.3);
    }}
    .card h2 {{
      font-size: 1.1rem;
      font-weight: 600;
      color: #e2e8f0;
      margin-bottom: 16px;
      display: flex;
      align-items: center;
      gap: 8px;
    }}
    #map {{
      height: 380px;
      width: 100%;
      border-radius: 8px;
    }}
    .chart-container {{
      position: relative;
      height: 320px;
      width: 100%;
    }}
    .anomalies-list {{
      max-height: 280px;
      overflow-y: auto;
    }}
    .anomaly-item {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      padding: 10px 14px;
      border-bottom: 1px solid #334155;
      font-size: 0.875rem;
    }}
    .anomaly-item:last-child {{
      border-bottom: none;
    }}
    .badge {{
      padding: 4px 8px;
      border-radius: 6px;
      font-size: 0.75rem;
      font-weight: 600;
      text-transform: uppercase;
    }}
    .badge-critical {{
      background: rgba(239, 68, 68, 0.2);
      color: #f87171;
      border: 1px solid #ef4444;
    }}
    .badge-warning {{
      background: rgba(245, 158, 11, 0.2);
      color: #fbbf24;
      border: 1px solid #f59e0b;
    }}
  </style>
</head>
<body>

  <div class="header">
    <div>
      <h1>Drone Telemetry Analytics</h1>
      <div class="subtitle">Interactive Flight Log & Safety Report</div>
    </div>
    <div class="subtitle">
      Log Duration: <strong>{duration_sec}s</strong> | Total Records: <strong>{record_count}</strong>
    </div>
  </div>

  <!-- Stat Cards Grid -->
  <div class="stats-grid">
    <div class="stat-card">
      <div class="label">Total Distance</div>
      <div class="value">{total_dist} <span class="unit">km</span></div>
    </div>
    <div class="stat-card">
      <div class="label">Max Speed</div>
      <div class="value">{speed_max} <span class="unit">m/s</span></div>
    </div>
    <div class="stat-card">
      <div class="label">Max Altitude</div>
      <div class="value">{alt_max} <span class="unit">m</span></div>
    </div>
    <div class="stat-card">
      <div class="label">End Battery</div>
      <div class="value">{battery_end} <span class="unit">%</span></div>
    </div>
    <div class="stat-card">
      <div class="label">Anomalies Detected</div>
      <div class="value" style="color: {anomaly_color};">
        {anomalies_count}
      </div>
    </div>
  </div>

  <!-- Main Grid: Map & Speed/Altitude Chart -->
  <div class="main-grid">
    <!-- Map Card -->
    <div class="card">
      <h2>🗺️ Flight Path & Trajectory Map</h2>
      <div id="map"></div>
    </div>

    <!-- Speed & Altitude Chart -->
    <div class="card">
      <h2>📈 Speed & Altitude Metrics</h2>
      <div class="chart-container">
        <canvas id="speedAltChart"></canvas>
      </div>
    </div>

    <!-- Battery Chart -->
    <div class="card">
      <h2>🔋 Battery Depletion Profile</h2>
      <div class="chart-container">
        <canvas id="batteryChart"></canvas>
      </div>
    </div>

    <!-- Anomalies List -->
    <div class="card">
      <h2>⚠️ Flight Anomaly Audit Log</h2>
      <div class="anomalies-list">
        {anomalies_html}
      </div>
    </div>
  </div>

  <script>
    // Initialize Leaflet Map
    const coords = {json.dumps(coords)};
    const launchCoord = {json.dumps(launch_coord)};
    const landingCoord = {json.dumps(landing_coord)};
    const anomalies = {json.dumps(anomalies_js)};

    const map = L.map('map').setView(launchCoord, 16);

    L.tileLayer('https://{{s}}.tile.openstreetmap.org/{{z}}/{{x}}/{{y}}.png', {{
      maxZoom: 19,
      attribution: '&copy; OpenStreetMap contributors'
    }}).addTo(map);

    // Draw Flight Polyline
    const polyline = L.polyline(coords, {{ color: '#38bdf8', weight: 4, opacity: 0.8 }}).addTo(map);
    map.fitBounds(polyline.getBounds());

    // Launch & Landing Markers
    L.circleMarker(launchCoord, {{ radius: 8, color: '#10b981', fillColor: '#10b981', fillOpacity: 0.9 }})
      .addTo(map).bindPopup('<b>🚀 Launch Point</b>');

    L.circleMarker(landingCoord, {{ radius: 8, color: '#6366f1', fillColor: '#6366f1', fillOpacity: 0.9 }})
      .addTo(map).bindPopup('<b>🛬 Landing Point</b>');

    // Anomaly Markers
    anomalies.forEach(a => {{
      L.circleMarker([a.lat, a.lon], {{ radius: 7, color: '#ef4444', fillColor: '#ef4444', fillOpacity: 0.9 }})
        .addTo(map).bindPopup(`<b>⚠️ ${{a.severity}}: ${{a.rule}}</b><br>Value: ${{a.value}}<br>Time: ${{a.timestamp}}`);
    }});

    // Initialize Chart.js
    const labels = {json.dumps(timestamps)};
    const altitudes = {json.dumps(altitudes)};
    const speeds = {json.dumps(speeds)};
    const batteries = {json.dumps(batteries)};

    // Speed & Altitude Chart
    const ctx1 = document.getElementById('speedAltChart').getContext('2d');
    new Chart(ctx1, {{
      type: 'line',
      data: {{
        labels: labels,
        datasets: [
          {{
            label: 'Speed (m/s)',
            data: speeds,
            borderColor: '#38bdf8',
            backgroundColor: 'rgba(56, 189, 248, 0.1)',
            yAxisID: 'ySpeed',
            tension: 0.3,
            fill: true
          }},
          {{
            label: 'Altitude (m)',
            data: altitudes,
            borderColor: '#a855f7',
            backgroundColor: 'rgba(168, 85, 247, 0.1)',
            yAxisID: 'yAlt',
            tension: 0.3,
            fill: true
          }}
        ]
      }},
      options: {{
        responsive: true,
        maintainAspectRatio: false,
        scales: {{
          x: {{ grid: {{ color: '#334155' }}, ticks: {{ color: '#94a3b8', display: false }} }},
          ySpeed: {{ type: 'linear', position: 'left', title: {{ display: true, text: 'Speed (m/s)', color: '#38bdf8' }}, grid: {{ color: '#334155' }}, ticks: {{ color: '#94a3b8' }} }},
          yAlt: {{ type: 'linear', position: 'right', title: {{ display: true, text: 'Altitude (m)', color: '#a855f7' }}, grid: {{ drawOnChartArea: false }}, ticks: {{ color: '#94a3b8' }} }}
        }},
        plugins: {{ legend: {{ labels: {{ color: '#f8fafc' }} }} }}
      }}
    }});

    // Battery Chart
    const ctx2 = document.getElementById('batteryChart').getContext('2d');
    new Chart(ctx2, {{
      type: 'line',
      data: {{
        labels: labels,
        datasets: [{{
          label: 'Battery (%)',
          data: batteries,
          borderColor: '#10b981',
          backgroundColor: 'rgba(16, 185, 129, 0.15)',
          tension: 0.2,
          fill: true
        }}]
      }},
      options: {{
        responsive: true,
        maintainAspectRatio: false,
        scales: {{
          x: {{ grid: {{ color: '#334155' }}, ticks: {{ color: '#94a3b8', display: false }} }},
          y: {{ min: 0, max: 100, title: {{ display: true, text: 'Battery (%)', color: '#10b981' }}, grid: {{ color: '#334155' }}, ticks: {{ color: '#94a3b8' }} }}
        }},
        plugins: {{ legend: {{ labels: {{ color: '#f8fafc' }} }} }}
      }}
    }});
  </script>
</body>
</html>
"""

    with open(html_path, mode="w", encoding="utf-8") as f:
        f.write(html_content)
