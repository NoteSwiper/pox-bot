from unittest.mock import MagicMock, call

from poxbot.core.cache import CacheStats
from poxbot.infrastructure.metrics.cache import record_cache_metrics


def test_record_cache_metrics_aggregates_cache_statistics() -> None:
    metrics = MagicMock()
    caches = (
        CacheStats(
            cache_id=1,
            namespace='settings',
            directory=None,
            memory_items=2,
            disk_items=3,
            total_items=4,
        ),
        CacheStats(
            cache_id=2,
            namespace='resources',
            directory=None,
            memory_items=1,
            disk_items=0,
            total_items=1,
        ),
    )

    record_cache_metrics(metrics, caches)

    assert metrics.set_gauge.call_args_list == [
        call(
            'poxbot_cache_instances',
            'Number of active cache instances.',
            2,
        ),
        call(
            'poxbot_cache_entries',
            'Total number of unique live cache entries.',
            5,
        ),
        call(
            'poxbot_cache_memory_entries',
            'Total number of live entries in cache memory.',
            3,
        ),
        call(
            'poxbot_cache_disk_entries',
            'Total number of live entries in cache storage.',
            3,
        ),
    ]


def test_record_cache_metrics_handle_empty_snapshot() -> None:
    metrics = MagicMock()

    record_cache_metrics(metrics, ())

    assert all(
        invocation.args[2] == 0 for invocation in metrics.set_gauge.call_args_list
    )
