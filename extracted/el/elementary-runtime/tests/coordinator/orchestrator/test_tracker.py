from elementary_runtime.coordinator.orchestrator.tracker import LeaseState, TaskTracker
from elementary_runtime.protocol.enums import HeartbeatStatus
from elementary_runtime.protocol.tasks.heartbeat import (
    HeartbeatTasksResponse,
    TaskHeartbeatStatus,
)

from ..factory import Factory
from ._support import run_sql_task


def test_track_lists_an_active_heartbeat() -> None:
    tracker = TaskTracker()
    task = run_sql_task()
    tracker.track(task)
    tracked = tracker.get(task.task_id)
    assert tracked is not None
    assert tracked.delivery_id == task.delivery_id
    assert tracked.needs_heartbeat is True
    assert [item.task_id for item in tracker.list_heartbeats()] == [task.task_id]


def test_renew_updates_delivery_and_returns_to_active() -> None:
    tracker = TaskTracker()
    task = run_sql_task()
    tracker.track(task)
    tracker.apply_heartbeat_statuses(
        [TaskHeartbeatStatus(task_id=task.task_id, status=HeartbeatStatus.STALE)]
    )
    assert tracker.renew(run_sql_task(delivery_id="delivery-2")) is True
    tracked = tracker.get(task.task_id)
    assert tracked is not None
    assert tracked.delivery_id == "delivery-2"
    assert tracked.state is LeaseState.ACTIVE
    assert tracker.list_heartbeats()[0].delivery_id == "delivery-2"


def test_renew_is_false_for_an_unknown_task() -> None:
    tracker = TaskTracker()
    assert tracker.renew(run_sql_task()) is False


def test_heartbeat_statuses_move_the_lease() -> None:
    tracker = TaskTracker()
    task = run_sql_task()
    tracker.track(task)
    response = HeartbeatTasksResponse.model_validate(
        Factory.heartbeat_response("completed")
    )
    tracker.apply_heartbeat_statuses(response.tasks)
    tracked = tracker.get(task.task_id)
    assert tracked is not None
    assert tracked.state is LeaseState.REVOKED
    assert tracked.needs_heartbeat is False
    assert tracked.can_retry is False
    assert tracked.should_submit is False
    tracker.apply_heartbeat_statuses(
        [TaskHeartbeatStatus(task_id=task.task_id, status=HeartbeatStatus.STALE)]
    )
    assert tracked.state is LeaseState.REVOKED
    tracker.release(task.task_id)
    assert len(tracker) == 0


def test_stale_keeps_the_result_submittable() -> None:
    tracker = TaskTracker()
    task = run_sql_task()
    tracker.track(task)
    tracker.apply_heartbeat_statuses(
        [TaskHeartbeatStatus(task_id=task.task_id, status=HeartbeatStatus.STALE)]
    )
    tracked = tracker.get(task.task_id)
    assert tracked is not None
    assert tracked.state is LeaseState.STALE
    assert tracked.should_submit is True
    assert tracker.list_heartbeats() == []
