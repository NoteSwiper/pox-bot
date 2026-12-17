from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from threading import RLock
from typing import TYPE_CHECKING
from weakref import WeakSet

if TYPE_CHECKING:
    from .manager import Cache


@dataclass(frozen=True, slots=True)
class CacheStats:
    cache_id: int
    namespace: str
    directory: Path | None
    memory_items: int
    disk_items: int
    total_items: int


class CacheManager:
    """Inspect live caches without extending their lifetimes."""

    def __init__(self) -> None:
        self._caches: WeakSet[Cache] = WeakSet()
        self._lock = RLock()

    def register(self, cache: Cache) -> None:
        with self._lock:
            self._caches.add(cache)

    def unregister(self, cache: Cache) -> None:
        with self._lock:
            self._caches.discard(cache)

    def snapshot(self) -> tuple[CacheStats, ...]:
        """Read current memory and disk counts, excluding closed caches."""
        with self._lock:
            caches = tuple(self._caches)

        stats = [stat for cache in caches if (stat := cache.inspect()) is not None]
        return tuple(sorted(stats, key=lambda stat: stat.cache_id))

    def get_count(self) -> int:
        """Sum live entries across caches, counting each key once per cache."""
        return sum(stat.total_items for stat in self.snapshot())


cache_manager = CacheManager()
