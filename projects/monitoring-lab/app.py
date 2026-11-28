import time
import random
from flask import Flask, request, Response
from prometheus_client import Counter, Histogram, Gauge, generate_latest, CONTENT_TYPE_LATEST

app = Flask(__name__)

# 1. TRAFFIC & 2. ERRORS: Count every request labeled by route and HTTP status code
REQUEST_COUNT = Counter(
    'http_requests_total',
    'Total HTTP requests',
    ['method', 'endpoint', 'status']
)

# 3. LATENCY: Measure how long requests take in buckets (seconds)
REQUEST_LATENCY = Histogram(
    'http_request_duration_seconds',
    'HTTP request latency in seconds',
    ['endpoint'],
    buckets=[0.05, 0.1, 0.25, 0.5, 1.0, 2.5]
)

# 4. SATURATION: Track how many requests are actively being processed right now
IN_PROGRESS = Gauge(
    'http_requests_in_progress',
    'Number of HTTP requests currently being processed'
)

@app.before_request
def before_request():
    # Skip tracking the /metrics endpoint itself so Prometheus scrapes don't skew your numbers
    if request.path != '/metrics':
        request.start_time = time.time()
        IN_PROGRESS.inc()

@app.after_request
def after_request(response):
    if request.path != '/metrics':
        IN_PROGRESS.dec()
        latency = time.time() - request.start_time
        
        REQUEST_LATENCY.labels(endpoint=request.path).observe(latency)
        REQUEST_COUNT.labels(
            method=request.method,
            endpoint=request.path,
            status=response.status_code
        ).inc()
    return response

@app.route('/')
def home():
    return "Home page is healthy!"

@app.route('/work')
def do_work():
    # Simulate variable response times (between 0.05s and 0.8s)
    time.sleep(random.uniform(0.05, 0.8))
    
    # Simulate a 20% chance of a server crash (HTTP 500 error)
    if random.random() < 0.2:
        return Response("Internal Server Error!", status=500)
        
    return "Work completed successfully!"

@app.route('/metrics')
def metrics():
    return generate_latest(), 200, {'Content-Type': CONTENT_TYPE_LATEST}

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
