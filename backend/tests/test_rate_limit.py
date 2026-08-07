from app.rate_limit import GuestRateLimiter


def test_guest_rate_limiter_rejects_requests_over_limit() -> None:
    limiter = GuestRateLimiter(limit=2)

    assert limiter.allow("client", now=0)
    assert limiter.allow("client", now=1)
    assert not limiter.allow("client", now=2)


def test_guest_rate_limiter_allows_requests_after_window() -> None:
    limiter = GuestRateLimiter(limit=1)

    assert limiter.allow("client", now=0)
    assert limiter.allow("client", now=60)
