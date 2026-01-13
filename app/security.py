import hmac
import hashlib
from .config import settings

def verify_signature(body: bytes, signature_header: str) -> bool:
    """
    Computes HMAC-SHA256 of the raw body using WEBHOOK_SECRET 
    and compares it with the provided hex signature.
    """
    if not settings.WEBHOOK_SECRET:
        return False
        
    expected_signature = hmac.new(
        settings.WEBHOOK_SECRET.encode(),
        body,
        hashlib.sha256
    ).hexdigest()
    
    return hmac.compare_digest(expected_signature, signature_header)