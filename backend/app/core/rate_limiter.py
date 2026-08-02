import time
import logging
from typing import Dict, List
from fastapi import Request, HTTPException, status

logger = logging.getLogger(__name__)

class SlidingWindowRateLimiter:
    def __init__(self, limit: int = 60, window_seconds: int = 60):
        """
        Sliding Window rate limiter.
        Default limit: 60 requests per 60 seconds (1 minute).
        """
        self.limit = limit
        self.window_seconds = window_seconds
        # Maps client_identifier (IP or key) to list of request timestamps
        self.requests: Dict[str, List[float]] = {}

    def check_limit(self, client_id: str):
        """
        Validates rate limit for a client.
        Raises HTTP 429 if the client has exceeded the limit.
        """
        current_time = time.time()
        
        # Initialize list of requests if client_id is new
        if client_id not in self.requests:
            self.requests[client_id] = []
            
        timestamps = self.requests[client_id]
        
        # Filter out timestamps older than the sliding window
        cutoff = current_time - self.window_seconds
        updated_timestamps = [t for t in timestamps if t > cutoff]
        self.requests[client_id] = updated_timestamps
        
        # Check if limit is exceeded
        if len(updated_timestamps) >= self.limit:
            logger.warning(f"Rate limit exceeded for client {client_id}. Limit: {self.limit}/{self.window_seconds}s")
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Rate limit exceeded. Maximum allowed: {self.limit} requests per {self.window_seconds} seconds."
            )
            
        # Record this request
        self.requests[client_id].append(current_time)

# Global rate limiter instance (e.g., limit to 30 requests per minute per IP for chat endpoints)
rate_limiter = SlidingWindowRateLimiter(limit=30, window_seconds=60)

def rate_limit(request: Request):
    """
    FastAPI dependency to rate limit by client host IP.
    """
    client_ip = request.client.host if request.client else "unknown_ip"
    rate_limiter.check_limit(client_ip)
