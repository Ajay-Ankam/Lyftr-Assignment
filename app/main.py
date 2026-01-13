import time
from typing import Optional, List
from fastapi import FastAPI, Request, Response, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field, validator
import re

from . import models, storage, logging_utils, metrics, security
from .config import settings
from .logging_utils import logger

# Initialize DB on startup
models.init_db()

app = FastAPI(title="Lyftr AI Webhook API")

# Add Middlewares
app.add_middleware(logging_utils.StructuredLoggingMiddleware)

# --- Pydantic Schemas ---

class WebhookPayload(BaseModel):
    message_id: str = Field(..., min_length=1)
    from_msisdn: str = Field(..., alias="from")
    to_msisdn: str = Field(..., alias="to")
    ts: str
    text: Optional[str] = Field(None, max_length=4096)

    @validator("from_msisdn", "to_msisdn")
    def validate_e164(cls, v):
        if not re.match(r"^\+\d+$", v):
            raise ValueError("Must be in E.164-like form (+ then digits)")
        return v

    @validator("ts")
    def validate_ts(cls, v):
        if not v.endswith("Z"):
            raise ValueError("Timestamp must be UTC with 'Z' suffix")
        return v

    class Config:
        populate_by_name = True

# --- Routes ---

@app.post("/webhook")
async def webhook(request: Request, db=Depends(storage.get_db)):
    body = await request.body()
    signature = request.headers.get("X-Signature")
    
    # 1. Signature Verification
    if not signature or not security.verify_signature(body, signature):
        request.state.webhook_info = {"result": "invalid_signature"}
        metrics.WEBHOOK_REQUESTS_TOTAL.labels(result="invalid_signature").inc()
        logger.error("Invalid signature", extra={"extra_info": {"result": "invalid_signature"}})
        raise HTTPException(status_code=401, detail="invalid_signature")

    # 2. Validation (Pydantic automatically handles this if we use the model in the signature, 
    # but we need the raw body for HMAC, so we parse manually)
    try:
        data = await request.json()
        payload = WebhookPayload(**data)
    except Exception as e:
        request.state.webhook_info = {"result": "validation_error"}
        metrics.WEBHOOK_REQUESTS_TOTAL.labels(result="validation_error").inc()
        raise HTTPException(status_code=422, detail=str(e))

    # 3. Persistence & Idempotency
    created, duplicate = storage.create_message(db, payload.dict(by_alias=True))
    
    result = "created" if created else "duplicate"
    request.state.webhook_info = {
        "message_id": payload.message_id,
        "dup": duplicate,
        "result": result
    }
    
    metrics.WEBHOOK_REQUESTS_TOTAL.labels(result=result).inc()
    return {"status": "ok"}

@app.get("/messages")
def list_messages(
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    from_msisdn: Optional[str] = Query(None, alias="from"),
    since: Optional[str] = None,
    q: Optional[str] = None,
    db=Depends(storage.get_db)
):
    msgs, total = storage.get_messages(db, limit, offset, from_msisdn, since, q)
    
    data = []
    for m in msgs:
        data.append({
            "message_id": m.message_id,
            "from": m.from_msisdn,
            "to": m.to_msisdn,
            "ts": m.ts,
            "text": m.text
        })
        
    return {
        "data": data,
        "total": total,
        "limit": limit,
        "offset": offset
    }

@app.get("/stats")
def get_stats(db=Depends(storage.get_db)):
    return storage.get_stats(db)

@app.get("/metrics")
def get_metrics():
    return metrics.get_metrics()

@app.get("/health/live", status_code=status.HTTP_200_OK)
def health_live():
    """
    Liveness probe: Returns 200 as long as the process is running.
    """
    return {"status": "alive"}

@app.get("/health/ready")
def health_ready(db=Depends(storage.get_db)):
    """
    Readiness probe: Returns 200 only if DB is reachable 
    and WEBHOOK_SECRET is configured.
    """
    # 1. Check if WEBHOOK_SECRET is set
    if not settings.WEBHOOK_SECRET or settings.WEBHOOK_SECRET == "":
        logger.error("Readiness check failed: WEBHOOK_SECRET not set")
        return Response(
            content='{"status": "unready", "reason": "missing secret"}', 
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            media_type="application/json"
        )
    
    # 2. Check if DB is reachable
    try:
        # We perform a simple execution to verify the connection
        from sqlalchemy import text
        db.execute(text("SELECT 1"))
    except Exception as e:
        logger.error(f"Readiness check failed: DB unreachable - {str(e)}")
        return Response(
            content='{"status": "unready", "reason": "db connection failed"}', 
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            media_type="application/json"
        )

    return {"status": "ready"}