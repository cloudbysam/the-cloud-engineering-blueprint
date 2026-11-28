# =====================================================================
# This Web App Exposes the /metrics endpoint for Prometheus monitoring
# =====================================================================

from flask import Flask
from prometheus_client import Counter, generate_latest, CONTENT_TYPE_LATEST

app = Flask(__name__)

# Create a basic metric to count total page visits
REQUEST_COUNT = Counter('app_requests_total', 'Total number of requests to the app')

@app.route('/')
def hello():
    REQUEST_COUNT.inc()  # Add 1 every time someone visits
    return "Hello! Your app is running and being monitored."

@app.route('/metrics')
def metrics():
    # Expose the metrics in plain text for Prometheus to scrape
    return generate_latest(), 200, {'Content-Type': CONTENT_TYPE_LATEST}

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
