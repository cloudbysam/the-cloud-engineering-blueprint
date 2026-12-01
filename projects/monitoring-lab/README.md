# Monitoring Lab: Flask, Prometheus, Grafana & Defensible Alerting

This lab instruments a Python **Flask** application with **Prometheus** metrics, visualizes them in **Grafana**, and demonstrates symptom-based alerting designed to avoid 3 AM alert fatigue.

## Project Structure

```text
monitoring-lab/
├── app.py               # Flask web application instrumented with Prometheus metrics
├── Dockerfile           # Builds the Python Flask application container
├── docker-compose.yml   # Orchestrates the Flask app, Prometheus, and Grafana
├── prometheus.yml       # Prometheus scrape configuration and rule loader
├── alerts.rules.yml     # Alerting rules (defensible 3 AM alert + deleted noisy alert)
├── alertmanager.yml     # Handles deduplication, grouping, silences, and routing to a notification receiver 
├──                      (like Slack, email, or a webhook).
└── README.md            # Lab setup and alerting design rationale
```

## Quick Start

1. **Navigate to the lab directory and start the stack:**
   ```bash
   cd projects/monitoring-lab
   docker compose up -d --build
   ```

2. **Access the services:**
   * **Flask App:** `http://localhost:5000` *(or your configured app port)*
   * **Prometheus:** `http://localhost:9090` (Check **Status -> Rules** and **Alerts**)
   * **Grafana:** `http://localhost:3000`      
   * **Alertmanager:** `http://localhost:9093`

3. **Verify Alert Firing:**
   Send sustained traffic to `/work` (which simulates a 20% HTTP `500` failure rate) at ~1–2 req/s for 5 minutes:
   ```bash
   while true; do
     status=\$(curl -s -o /dev/null -w "%{http_code}" http://localhost:5000/work)
     echo "\((date +\%H:\%M:\%S) - HTTP\)status"
     sleep 0.5
   done
   ```
   Open `http://localhost:9090/alerts` to watch `HighHttpErrorRate` move from **Inactive** -> **Pending** -> **Firing**

---

## Alerting Philosophy & Design Decisions

### 1. Defensible 3 AM Alert: `HighHttpErrorRate`

* **Rule:** Fires when `5xx` HTTP responses exceed **5%** of total requests for **5 consecutive minutes** (`for: 5m`), provided total traffic is above **0.5 requests/second**.
* **User Impact:** Real users are actively receiving `500` server errors from the Flask app and cannot complete requests.
* **Noise Protection:** Requiring both a 5-minute sustained window and a minimum traffic threshold prevents false alarms at 3 AM from brief network blips or isolated health-check failures during low-traffic hours.
* **Actionability:** The on-call engineer can immediately inspect Flask container logs, check recent code or dependency changes, and restart or roll back the failing service.

### 2. Deliberately Deleted Alert: `HighCpuUsage`

* **Rule (Deleted):** `100 - (avg by (instance) (rate(node_cpu_seconds_total{mode="idle"}[1m])) * 100) > 75` for `30s`.
* **Why It Is Noisy:** High CPU utilization is a **cause**, not a user-facing symptom. A 30-second spike frequently happens during normal background tasks (such as backups, log rotation, or garbage collection) without affecting users.
* **Why It Was Removed:** If high CPU actually harms users by causing errors or timeouts, symptom-based alerts like `HighHttpErrorRate` will catch it. Waking an engineer up at 3 AM for a brief CPU spike creates alert fatigue with no clear action to take.

