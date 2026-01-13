from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST
from fastapi import Response

# 1. Counter for total HTTP requests
HTTP_REQUESTS_TOTAL = Counter(
    "http_requests_total", 
    "Total HTTP requests", 
    ["path", "status"]
)

# 2. Counter for webhook outcomes
WEBHOOK_REQUESTS_TOTAL = Counter(
    "webhook_requests_total", 
    "Total webhook processing outcomes", 
    ["result"]
)

# 3. Latency measurement
REQUEST_LATENCY = Histogram(
    "request_latency_ms", 
    "Request latency in milliseconds",
    buckets=[10, 50, 100, 200, 500, 1000, 2000, 5000]
)

def get_metrics():
    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)