"""A small sliding-window rate limiter with an injectable clock."""

from __future__ import annotations

import time
from collections import defaultdict, deque


class RateLimiter:
    """Allow at most ``max_calls`` events per key inside a time window."""

    def __init__(self, max_calls: int = 5, window_seconds: float = 60.0, clock=None) -> None:
        if max_calls < 1:
            raise ValueError("max_calls must be at least 1")
        if window_seconds <= 0:
            raise ValueError("window_seconds must be positive")
        self.max_calls = max_calls
        self.window_seconds = float(window_seconds)
        self.clock = clock if clock is not None else time.monotonic
        self._events: dict = defaultdict(deque)

    def allow(self, key: str) -> bool:
        """Record an event for ``key`` and return True if it is within budget."""
        now = self.clock()
        bucket = self._events[key]
        cutoff = now - self.window_seconds
        while bucket and bucket[0] <= cutoff:
            bucket.popleft()
        if len(bucket) >= self.max_calls:
            return False
        bucket.append(now)
        return True

    def reset(self, key: str = None) -> None:
        if key is None:
            self._events.clear()
        else:
            self._events.pop(key, None)
