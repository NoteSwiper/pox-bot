import asyncio

import pytest

from poxbot.services.task import TaskManager


async def test_completed_tasks_return_results_and_are_removed() -> None:
    manager = TaskManager()

    task = manager.create('result', asyncio.sleep(0, result=42))
    assert task in manager.tasks
    assert await task == 42
    assert task not in manager.tasks


async def test_failed_tasks_are_logged_and_removed(caplog) -> None:
    manager = TaskManager()

    async def fail() -> None:
        await asyncio.sleep(0)
        raise ValueError('task failed')

    task = manager.create('failure', fail())
    with pytest.raises(ValueError, match='task failed'):
        await task

    assert task not in manager.tasks
    assert 'Failed to complete task (ValueError): task failed' in caplog.text
    record = next(record for record in caplog.records if record.exc_info)
    assert record.exc_info is not None
    assert isinstance(record.exc_info[1], ValueError)


async def test_cancel_only_targets_matching_names() -> None:
    manager = TaskManager()
    blocker = asyncio.Event()
    first = manager.create('matching', blocker.wait())
    second = manager.create('matching', blocker.wait())
    other = manager.create('other', blocker.wait())
    try:
        manager.cancel('matching')
        await asyncio.gather(first, second, return_exceptions=True)

        assert first.cancelled()
        assert second.cancelled()
        assert not other.done()
    finally:
        await manager.cancel_all()


async def test_cancel_all_awaits_task_cleanup() -> None:
    manager = TaskManager()
    started = asyncio.Event()
    cleaned = asyncio.Event()

    async def worker() -> None:
        started.set()
        try:
            await asyncio.Event().wait()
        finally:
            await asyncio.sleep(0)
            cleaned.set()

    task = manager.create('worker', worker())
    await started.wait()
    await manager.cancel_all()

    assert cleaned.is_set()
    assert task.cancelled()
    assert not manager.tasks
    await manager.cancel_all()


async def test_cancel_all_can_run_inside_managed_task() -> None:
    manager = TaskManager()
    worker = manager.create('worker', asyncio.Event().wait())
    caller = manager.create('shutdown', manager.cancel_all())

    await asyncio.wait_for(caller, timeout=1)

    assert worker.cancelled()
    assert not caller.cancelled()
    assert not manager.tasks
