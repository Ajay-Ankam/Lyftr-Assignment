# Lyftr AI - Containerized Webhook API
A production-ready FastAPI service designed to ingest WhatsApp-like messages with high reliability, security (HMAC), and observability.

## Setup Used
- **Environment**: VSCode + Docker
- **AI Tools**: Gemini 3 Flash for structure and boilerplate generation.

## How to Run
1.  **Start the stack**:
    ```bash
    make up
    ```
    The API will be available at `http://localhost:8000`.

2.  **Endpoints**:
    - `POST /webhook`: Ingest messages (requires HMAC signature).
    - `GET /messages`: Paginated list with filters (`from`, `since`, `q`).
    - `GET /stats`: Message analytics.
    - `GET /metrics`: Prometheus metrics.
    - `GET /health/ready`: Readiness probe.

## Design Decisions
- **HMAC Verification**: Implemented in a security utility that reads the raw request body before Pydantic parsing to ensure signature integrity.
- **Idempotency**: Handled at the database level using a Primary Key on `message_id`. The application catches `IntegrityError` and returns a 200 status to satisfy the "exactly once" ingestion requirement without erroring the caller.
- **Logging**: Custom `JsonFormatter` used with a middleware to ensure every request generates a single-line JSON log containing `request_id` and `latency_ms`.
- **Database**: SQLite used with `check_same_thread: False` to allow FastAPI's async execution context to interact with the connection pool safely.

## Metrics
- `http_requests_total`: Tracks all hits by path and status.
- `webhook_requests_total`: Tracks outcomes (`created`, `duplicate`, `invalid_signature`).