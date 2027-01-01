import asyncio

from elementary_runtime.coordinator.orchestrator.outbox import ResultOutbox

from ._support import run_sql_result, run_sql_task


async def test_put_peek_and_remove() -> None:
    task = run_sql_task()
    outbox = ResultOutbox()
    outbox.put(run_sql_result(task))
    assert len(outbox) == 1
    peeked = outbox.peek_batch(10)
    assert [result.task_id for result in peeked] == [task.task_id]
    assert len(outbox) == 1
    outbox.remove([task.task_id])
    assert len(outbox) == 0
    assert outbox.peek_batch(10) == []


async def test_wait_for_results_wakes_when_one_arrives() -> None:
    task = run_sql_task()
    outbox = ResultOutbox()
    waiting = asyncio.create_task(outbox.wait_for_results())
    await asyncio.sleep(0)
    assert not waiting.done()
    outbox.put(run_sql_result(task))
    await waiting


async def test_wait_until_empty_times_out_while_pending() -> None:
    outbox = ResultOutbox()
    outbox.put(run_sql_result(run_sql_task()))
    assert await outbox.wait_until_empty(0.01) is False
    outbox.remove([run_sql_task().task_id])
    assert await outbox.wait_until_empty(0.01) is True
