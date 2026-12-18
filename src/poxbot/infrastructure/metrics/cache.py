from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING

from ...core.cache import CacheStats, cache_manager

if TYPE_CHECKING:
    from ...application.bot import PoxBot
    from ...shared.utils.metrics import Metrics


CACHE_METRICS_INTERVAL_SECONDS = 60.0


def record_cache_metrics(
    metrics: Metrics,
    caches: tuple[CacheStats, ...],
) -> None:
    metrics.set_gauge(
        'poxbot_cache_instances',
        'Number of active cache instances.',
        len(caches),
    )
    metrics.set_gauge(
        'poxbot_cache_entries',
        'Total number of unique live cache entries.',
        sum(cache.total_items for cache in caches),
    )
    metrics.set_gauge(
        'poxbot_cache_memory_entries',
        'Total number of live entries in cache memory.',
        sum(cache.memory_items for cache in caches),
    )
    metrics.set_gauge(
        'poxbot_cache_disk_entries',
        'Total number of live entries in cache storage.',
        sum(cache.disk_items for cache in caches),
    )


async def run_cache_metrics(bot: PoxBot) -> None:
    while True:
        if bot.metrics is None:
            return

        try:
            caches = await asyncio.to_thread(cache_manager.snapshot)
            record_cache_metrics(bot.metrics, caches)
        except Exception:
            bot.logger.exception('Failed to collect cache metrics.')

        await asyncio.sleep(CACHE_METRICS_INTERVAL_SECONDS)
