import json

import httpx
import pytest

from mistralai.workflows.protocol.v1.events import WorkflowEventType
from mistralai.workflows.testing.workflow_helpers import stream_workflow_events


def _terminal_event(
    workflow_exec_id: str,
    *,
    event_type: WorkflowEventType = WorkflowEventType.WORKFLOW_EXECUTION_COMPLETED,
    root_workflow_exec_id: str | None = None,
    broker_sequence: int = 1,
) -> dict[str, object]:
    attributes: dict[str, object] = {
        "task_id": "task-1",
        "result": {"type": "json", "value": "done"},
    }
    if event_type is WorkflowEventType.WORKFLOW_EXECUTION_FAILED:
        attributes = {"task_id": "task-1", "failure": {"message": "workflow failed"}}
    elif event_type is WorkflowEventType.WORKFLOW_EXECUTION_CANCELED:
        attributes = {"task_id": "task-1", "reason": "canceled by user"}
    elif event_type is WorkflowEventType.WORKFLOW_EXECUTION_CONTINUED_AS_NEW:
        attributes = {
            "task_id": "task-1",
            "new_execution_run_id": f"run-{workflow_exec_id}-new",
            "workflow_name": "workflow-1",
            "input": {"type": "json", "value": "done"},
        }
    return {
        "stream": "events",
        "data": {
            "event_id": f"event-{broker_sequence}",
            "root_workflow_exec_id": root_workflow_exec_id or workflow_exec_id,
            "workflow_exec_id": workflow_exec_id,
            "workflow_run_id": f"run-{workflow_exec_id}",
            "workflow_name": "workflow-1",
            "event_type": event_type,
            "attributes": attributes,
        },
        "workflow_context": {
            "namespace": "customer:workspace",
            "workflow_name": "workflow-1",
            "workflow_exec_id": workflow_exec_id,
        },
        "broker_sequence": broker_sequence,
    }


class TestStreamWorkflowEvents:
    async def test_reconnects_after_stream_read_error(self) -> None:
        completed_event = _terminal_event("exec-1")
        responses = [
            "event: error\n"
            'data: {"error":"Stream read error: Failed to read stream: nats: timeout","reason":"read_error"}\n'
            "retry: 0\n\n",
            f"data: {json.dumps(completed_event)}\n\n",
        ]
        requests: list[httpx.Request] = []

        def handle(request: httpx.Request) -> httpx.Response:
            requests.append(request)
            return httpx.Response(200, text=responses.pop(0))

        async with httpx.AsyncClient(base_url="http://test", transport=httpx.MockTransport(handle)) as client:
            events = await stream_workflow_events(client, "exec-1")

        assert events == [completed_event]
        assert len(requests) == 2
        assert all(request.url.params["start_seq"] == "0" for request in requests)

    async def test_root_stream_reconnects_and_waits_for_root_completion(self) -> None:
        child_completed = _terminal_event("child-exec", root_workflow_exec_id="root-exec", broker_sequence=1)
        root_completed = _terminal_event("root-exec", broker_sequence=2)
        responses = [
            f"data: {json.dumps(child_completed)}\n\n"
            "event: error\n"
            'data: {"error":"Stream read error: Failed to read stream: nats: timeout","reason":"read_error"}\n'
            "retry: 0\n\n",
            f"data: {json.dumps(root_completed)}\n\n",
        ]
        requests: list[httpx.Request] = []

        def handle(request: httpx.Request) -> httpx.Response:
            requests.append(request)
            return httpx.Response(200, text=responses.pop(0))

        async with httpx.AsyncClient(base_url="http://test", transport=httpx.MockTransport(handle)) as client:
            events = await stream_workflow_events(client, "root-exec", include_child_workflows=True)

        assert events == [child_completed, root_completed]
        assert len(requests) == 2
        assert all(request.url.params["root_workflow_exec_id"] == "root-exec" for request in requests)
        assert all("workflow_exec_id" not in request.url.params for request in requests)
        assert [request.url.params["start_seq"] for request in requests] == ["0", "2"]

    @pytest.mark.parametrize(
        "event_type",
        [
            WorkflowEventType.WORKFLOW_EXECUTION_FAILED,
            WorkflowEventType.WORKFLOW_EXECUTION_CANCELED,
            WorkflowEventType.WORKFLOW_EXECUTION_CONTINUED_AS_NEW,
        ],
    )
    async def test_returns_on_non_completed_terminal_event(self, event_type: WorkflowEventType) -> None:
        terminal_event = _terminal_event("exec-1", event_type=event_type)
        requests: list[httpx.Request] = []

        def handle(request: httpx.Request) -> httpx.Response:
            requests.append(request)
            return httpx.Response(200, text=f"data: {json.dumps(terminal_event)}\n\n")

        async with httpx.AsyncClient(base_url="http://test", transport=httpx.MockTransport(handle)) as client:
            events = await stream_workflow_events(client, "exec-1")

        assert events == [terminal_event]
        assert len(requests) == 1

    async def test_child_terminal_event_does_not_end_root_scoped_stream(self) -> None:
        # A child failing is terminal for the child, not for the root execution
        # the stream is scoped to.
        child_failed = _terminal_event(
            "child-exec",
            event_type=WorkflowEventType.WORKFLOW_EXECUTION_FAILED,
            root_workflow_exec_id="root-exec",
            broker_sequence=1,
        )
        root_completed = _terminal_event("root-exec", broker_sequence=2)
        responses = [
            f"data: {json.dumps(child_failed)}\n\n",
            f"data: {json.dumps(root_completed)}\n\n",
        ]
        requests: list[httpx.Request] = []

        def handle(request: httpx.Request) -> httpx.Response:
            requests.append(request)
            return httpx.Response(200, text=responses.pop(0))

        async with httpx.AsyncClient(base_url="http://test", transport=httpx.MockTransport(handle)) as client:
            events = await stream_workflow_events(client, "root-exec", include_child_workflows=True)

        assert events == [child_failed, root_completed]
        assert [request.url.params["start_seq"] for request in requests] == ["0", "2"]
