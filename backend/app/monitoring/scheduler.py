"""Native asyncio background monitoring scheduler decoupled from FastAPI routes."""

from __future__ import annotations

import asyncio
import inspect
import logging
from collections.abc import Awaitable, Callable
from datetime import datetime, timezone
from typing import Any

logger = logging.getLogger(__name__)

CycleCallback = Callable[[], Awaitable[Any] | Any]
IntervalProvider = Callable[[], int | float]


class MonitoringScheduler:
    """Periodic asyncio scheduler with safe exception isolation and graceful stop."""

    def __init__(
        self,
        cycle_callback: CycleCallback | None = None,
        interval_provider: IntervalProvider | None = None,
        default_interval_seconds: int = 60,
        min_interval_seconds: int = 5,
    ) -> None:
        self._cycle_callback = cycle_callback
        self._interval_provider = interval_provider
        self._default_interval_seconds = max(1, int(default_interval_seconds))
        self._min_interval_seconds = max(1, int(min_interval_seconds))

        self._task: asyncio.Task[None] | None = None
        self._stop_event: asyncio.Event | None = None
        self._cycle_lock: asyncio.Lock | None = None
        self._running: bool = False
        self._interval_seconds: int = max(
            self._min_interval_seconds, self._default_interval_seconds
        )
        self._last_cycle_at: datetime | None = None
        self._cycles_completed: int = 0
        self._last_error: str | None = None

    def _get_lock(self) -> asyncio.Lock:
        if self._cycle_lock is None:
            self._cycle_lock = asyncio.Lock()
        return self._cycle_lock

    def _resolve_interval(self) -> int:
        interval = self._default_interval_seconds
        if self._interval_provider is not None:
            try:
                provided = self._interval_provider()
                interval = int(provided)
            except Exception as exc:
                logger.warning("Failed to resolve monitoring interval: %s", exc)
        resolved = max(self._min_interval_seconds, interval)
        self._interval_seconds = resolved
        return resolved

    async def run_once(self) -> Any:
        """Execute a single monitoring cycle safely without propagating cycle errors."""
        async with self._get_lock():
            try:
                result: Any = None
                if self._cycle_callback is not None:
                    raw = self._cycle_callback()
                    if inspect.isawaitable(raw):
                        result = await raw
                    else:
                        result = raw
                self._last_cycle_at = datetime.now(timezone.utc)
                self._cycles_completed += 1
                self._last_error = None
                return result
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                logger.exception("Monitoring scheduler cycle failed: %s", exc)
                self._last_cycle_at = datetime.now(timezone.utc)
                self._last_error = str(exc) or exc.__class__.__name__
                return None

    async def _loop(self) -> None:
        """Background loop executing cycles until stopped or cancelled."""
        try:
            while self._running:
                await self.run_once()
                if not self._running or self._stop_event is None:
                    break
                interval = self._resolve_interval()
                try:
                    await asyncio.wait_for(self._stop_event.wait(), timeout=interval)
                    # Stop event was set before timeout elapsed.
                    break
                except (asyncio.TimeoutError, TimeoutError):
                    continue
        except asyncio.CancelledError:
            pass
        finally:
            self._running = False

    async def start(self) -> None:
        """Start the background monitoring loop if not already running."""
        if self._task is not None and not self._task.done():
            return
        self._stop_event = asyncio.Event()
        self._running = True
        self._resolve_interval()
        self._task = asyncio.create_task(
            self._loop(),
            name="netguard-monitoring-scheduler",
        )

    async def stop(self, timeout_seconds: float = 0.5) -> None:
        """Signal the background loop to stop and await graceful cancellation."""
        self._running = False
        if self._stop_event is not None:
            self._stop_event.set()

        task = self._task
        self._task = None
        if task is None or task.done():
            return

        try:
            await asyncio.wait_for(asyncio.shield(task), timeout=timeout_seconds)
        except (asyncio.TimeoutError, TimeoutError):
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass
        except asyncio.CancelledError:
            pass

    def get_status(self) -> dict[str, Any]:
        """Return a snapshot of current scheduler state and cycle statistics."""
        interval = self._resolve_interval()
        is_running = bool(
            self._running and self._task is not None and not self._task.done()
        )
        return {
            "running": is_running,
            "interval_seconds": interval,
            "last_cycle_at": self._last_cycle_at,
            "cycles_completed": self._cycles_completed,
            "last_error": self._last_error,
        }
