"""Sliding-window rate limiter and per-target concurrency lock for assessments."""

from __future__ import annotations

import threading
import time
from collections import defaultdict, deque
from collections.abc import Callable, Iterator
from contextlib import contextmanager

from app.core.exceptions import (
    ConflictError,
    RateLimitExceededError,
    ValidationDomainError,
)


class AssessmentRateLimiter:
    """Thread-safe sliding-window rate limiter and target lock for assessment runs."""

    def __init__(
        self,
        max_requests: int = 5,
        window_seconds: int = 60,
        clock: Callable[[], float] | None = None,
    ) -> None:
        if max_requests < 1:
            raise ValidationDomainError(
                "max_requests must be at least 1.",
                code="INVALID_RATE_LIMIT_CONFIG",
            )
        if window_seconds < 1:
            raise ValidationDomainError(
                "window_seconds must be at least 1.",
                code="INVALID_RATE_LIMIT_CONFIG",
            )
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._clock: Callable[[], float] = clock or time.monotonic
        self._lock = threading.Lock()
        self._requests: dict[str, deque[float]] = defaultdict(deque)
        self._active_targets: set[str] = set()

    def _prune(self, bucket: deque[float], now: float) -> None:
        cutoff = now - float(self.window_seconds)
        while bucket and bucket[0] <= cutoff:
            bucket.popleft()

    def check_rate_limit(self, key: str = "global") -> None:
        """Record a request under `key` or raise RateLimitExceededError (429)."""
        bucket_key = (key or "global").strip() or "global"
        with self._lock:
            now = self._clock()
            bucket = self._requests[bucket_key]
            self._prune(bucket, now)
            if len(bucket) >= self.max_requests:
                retry_after = max(1, int(self.window_seconds - (now - bucket[0])) + 1)
                raise RateLimitExceededError(
                    f"Assessment rate limit exceeded ({self.max_requests} requests per {self.window_seconds}s).",
                    details=[
                        {
                            "key": bucket_key,
                            "max_requests": self.max_requests,
                            "window_seconds": self.window_seconds,
                            "retry_after_seconds": retry_after,
                        }
                    ],
                )
            bucket.append(now)

    def acquire_target(self, key: str) -> None:
        """Acquire exclusive in-progress lock for `key` or raise ConflictError (409)."""
        target_key = key.strip()
        if not target_key:
            raise ValidationDomainError(
                "Target lock key must not be empty.",
                code="INVALID_TARGET_LOCK_KEY",
            )
        with self._lock:
            if target_key in self._active_targets:
                raise ConflictError(
                    f"An assessment for target '{target_key}' is already running.",
                    code="ASSESSMENT_TARGET_LOCKED",
                    details=[{"target": target_key}],
                )
            self._active_targets.add(target_key)

    def release_target(self, key: str) -> None:
        """Release exclusive lock for `key` (idempotent)."""
        target_key = key.strip()
        with self._lock:
            self._active_targets.discard(target_key)

    def is_target_locked(self, key: str) -> bool:
        """Return whether `key` currently holds an active assessment lock."""
        target_key = key.strip()
        with self._lock:
            return target_key in self._active_targets

    @contextmanager
    def target_lock(self, key: str) -> Iterator[None]:
        """Context manager ensuring `acquire_target` is always paired with `release_target`."""
        self.acquire_target(key)
        try:
            yield
        finally:
            self.release_target(key)

    def reset(self) -> None:
        """Clear all recorded rate-limit timestamps and active target locks (for tests)."""
        with self._lock:
            self._requests.clear()
            self._active_targets.clear()
