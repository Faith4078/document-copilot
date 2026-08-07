import time
from collections import defaultdict, deque

from fastapi import HTTPException, Request, status

from app.config import settings


class GuestRateLimiter:
    def __init__(self, limit: int, window_seconds: int = 60) -> None:
        self.limit = limit
        self.window_seconds = window_seconds
        self.requests: dict[str, deque[float]] = defaultdict(deque)

    def allow(self, key: str, now: float | None = None) -> bool:
        timestamp = time.monotonic() if now is None else now
        attempts = self.requests[key]
        cutoff = timestamp - self.window_seconds
        while attempts and attempts[0] <= cutoff:
            attempts.popleft()
        if len(attempts) >= self.limit:
            return False
        attempts.append(timestamp)
        return True


async def enforce_guest_rate_limit(request: Request) -> None:
    client = request.client.host if request.client else "unknown"
    if not request.app.state.guest_rate_limiter.allow(client):
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS,
            "Guest message limit reached. Wait a minute or sign in to continue.",
            headers={"Retry-After": "60"},
        )


def create_guest_rate_limiter() -> GuestRateLimiter:
    return GuestRateLimiter(settings.guest_requests_per_minute)
