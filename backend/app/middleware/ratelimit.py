"""Tiny in-memory sliding-window limiter. Per-process only; move to Redis when running several workers."""
import time
from collections import defaultdict, deque

from app.core.errors import TooManyAttempts


class AttemptLimiter:
    def __init__(self, max_attempts: int, window_seconds: int) -> None:
        self.max, self.window = max_attempts, window_seconds
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    def _prune(self, key: str) -> deque[float]:
        q, cutoff = self._hits[key], time.monotonic() - self.window
        while q and q[0] < cutoff:
            q.popleft()
        return q

    def check(self, key: str) -> None:
        if len(self._prune(key)) >= self.max:
            raise TooManyAttempts("Too many attempts. Please wait a few minutes and try again.")

    def record(self, key: str) -> None:
        self._prune(key).append(time.monotonic())

    def reset(self, key: str) -> None:
        self._hits.pop(key, None)

    def clear(self) -> None:
        self._hits.clear()


login_limiter = AttemptLimiter(max_attempts=5, window_seconds=15 * 60)
forgot_limiter = AttemptLimiter(max_attempts=5, window_seconds=60 * 60)
