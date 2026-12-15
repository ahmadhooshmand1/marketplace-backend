import math
import threading
import time
from collections import deque

from fastapi import HTTPException, Request, status
from src.config import settings


class RateLimiter:
    """Thread-safe in-memory Sliding Window Log rate limiter (amortized O(1))."""

    def __init__(
        self,
        max_requests: int,
        window_seconds: int,
        key_prefix: str = "rl",
        max_keys: int = 10_000,
    ) -> None:
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self.key_prefix = key_prefix
        self.max_keys = max_keys
        self._hits: dict[str, deque[float]] = {}
        self._lock = threading.Lock()

    def _cleanup_expired_keys(self, now: float) -> None:
        cutoff = now - self.window_seconds
        expired_keys = [
            key for key, dq in self._hits.items() if not dq or dq[-1] <= cutoff
        ]
        for key in expired_keys:
            del self._hits[key]

        # Hard cap: evict oldest keys if still above max_keys
        while len(self._hits) >= self.max_keys:
            oldest_key = next(iter(self._hits))
            del self._hits[oldest_key]

    def _get_client_ip(self, request: Request) -> str:
        return request.client.host if request.client else "unknown"

    def __call__(self, request: Request) -> None:
        if not settings.rate_limit_enabled:
            return
        client_ip = self._get_client_ip(request)
        key = f"{self.key_prefix}:{client_ip}"
        now = time.monotonic()
        cutoff = now - self.window_seconds

        with self._lock:
            dq = self._hits.get(key)
            if dq is None:
                if len(self._hits) >= self.max_keys:
                    self._cleanup_expired_keys(now)
                dq = deque()
                self._hits[key] = dq

            while dq and dq[0] <= cutoff:
                dq.popleft()

            if len(dq) >= self.max_requests:
                retry_after = max(1, math.ceil(dq[0] + self.window_seconds - now))
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail="Too many requests. Please try again later.",
                    headers={"Retry-After": str(retry_after)},
                )

            dq.append(now)

    def reset(self) -> None:
        """Clear stored rate-limit buckets (useful for tests)."""
        with self._lock:
            self._hits.clear()


# Standard limits for Auth endpoints
login_rate_limiter = RateLimiter(max_requests=5, window_seconds=60, key_prefix="login")
register_rate_limiter = RateLimiter(max_requests=10, window_seconds=60, key_prefix="register")
refresh_rate_limiter = RateLimiter(max_requests=20, window_seconds=60, key_prefix="refresh")