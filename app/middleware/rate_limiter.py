from fastapi import Request
from fastapi.responses import JSONResponse
import structlog

logger = structlog.get_logger(__name__)

# Basic in-memory rate limiter using sliding window or token bucket
# For production, replace dict with Redis.

class RateLimiter:
    def __init__(self, requests_per_minute: int = 60):
        self.limit = requests_per_minute
        self.requests: dict[str, list[float]] = {}

    def is_allowed(self, ip: str) -> bool:
        import time
        now = time.time()
        
        if ip not in self.requests:
            self.requests[ip] = []
            
        # Clean up old requests (> 60s)
        self.requests[ip] = [req_time for req_time in self.requests[ip] if now - req_time < 60]
        
        if len(self.requests[ip]) >= self.limit:
            return False
            
        self.requests[ip].append(now)
        return True

limiter = RateLimiter(requests_per_minute=100)

async def rate_limit_middleware(request: Request, call_next):
    client_ip = request.client.host if request.client else "unknown"
    
    if not limiter.is_allowed(client_ip):
        logger.warning("Rate limit exceeded", ip=client_ip, path=request.url.path)
        return JSONResponse(status_code=429, content={"error": "Too Many Requests"})
        
    return await call_next(request)
