import json
import logging
import time
import uuid
from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

class JsonFormatter(logging.Formatter):
    def format(self, record):
        log_record = {
            "ts": self.formatTime(record, self.datefmt),
            "level": record.levelname,
            "message": record.getMessage(),
            "request_id": getattr(record, "request_id", "system"),
        }
        # Add extra fields if they exist
        if hasattr(record, "extra_info"):
            log_record.update(record.extra_info)
        return json.dumps(log_record)

def setup_logging(log_level="INFO"):
    logger = logging.getLogger("app_logger")
    logger.setLevel(log_level)
    
    handler = logging.StreamHandler()
    formatter = JsonFormatter(datefmt="%Y-%m-%dT%H:%M:%SZ")
    handler.setFormatter(formatter)
    
    logger.addHandler(handler)
    return logger

logger = setup_logging()

class StructuredLoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        start_time = time.time()
        request_id = str(uuid.uuid4())
        
        # Attach request_id to request state for access in routes
        request.state.request_id = request_id
        
        response = await call_next(request)
        
        process_time_ms = round((time.time() - start_time) * 1000, 2)
        
        log_extra = {
            "request_id": request_id,
            "method": request.method,
            "path": request.url.path,
            "status": response.status_code,
            "latency_ms": process_time_ms
        }
        
        # Special handling for /webhook specific fields
        if hasattr(request.state, "webhook_info"):
            log_extra.update(request.state.webhook_info)

        logger.info(f"Request {request.method} {request.url.path}", extra={"extra_info": log_extra, "request_id": request_id})
        
        response.headers["X-Request-ID"] = request_id
        return response