import asyncio
import json
from collections.abc import Callable
from typing import Any
from urllib.parse import urlencode

import pytest
from jsonschema import Draft202012Validator
from temporalio.api.enums.v1 import EventType
from temporalio.client import WorkflowHandle

import mistralai.workflows as workflows
from mistralai.workflows.core.definition.workflow_definition import get_workflow_definition
from mistralai.workflows.plugins.triggers import TriggerEvent, github, github_summaries, linear, linear_summaries, slack
from mistralai.workflows.testing import create_test_worker


@workflows.workflow.define(name="test-triggered-workflow")
class TriggeredWorkflow:
    @workflows.workflow.entrypoint
    async def run(self, event: TriggerEvent) -> dict[str, Any]:
        return {"event_type": event.header("X-GitHub-Event"), "body": event.body}


@workflows.workflow.define(name="test-triggered-github-workflow")
class TriggeredGithubWorkflow:
    @workflows.workflow.entrypoint
    async def run(self, event: github.Event) -> str:
        match event:
            case github.Push(body=body):
                return f"push to {body.repository.full_name}"
            case _:
                return type(event).__name__


@workflows.activity()
async def describe_github_event(event: github.Event) -> str:
    return f"{type(event).__name__} to {event.body.repository.full_name}" if isinstance(event, github.Push) else ""


@workflows.workflow.define(name="test-triggered-push-workflow")
class TriggeredPushWorkflow:
    @workflows.workflow.entrypoint
    async def run(self, event: github.Push) -> str:
        # Passed to an activity as the provider's root class: it comes back as a Push.
        return await describe_github_event(event)


@workflows.activity()
async def describe_comment(comment: github_summaries.PullRequestCommentSummary) -> str:
    return f"{type(comment).__name__}: {comment.kind} by {comment.author} on {comment.path}:{comment.line}"


@workflows.workflow.define(name="test-triggered-review-comment-workflow")
class TriggeredReviewCommentWorkflow:
    @workflows.workflow.entrypoint
    async def run(self, event: github.PullRequestReviewCommentEvent) -> str:
        # A summary crosses the activity boundary and comes back as the same class.
        return await describe_comment(github_summaries.PullRequestCommentSummary.from_body(event.body))


@workflows.activity()
async def describe_linear_comment(comment: linear_summaries.IssueCommentSummary) -> str:
    return f"{type(comment).__name__}: {comment.comment_id} by {comment.author_id} on {comment.issue_identifier}"


@workflows.workflow.define(name="test-triggered-linear-comment-workflow")
class TriggeredLinearCommentWorkflow:
    @workflows.workflow.entrypoint
    async def run(self, event: linear.IssueCommentCreated) -> str:
        comment = linear_summaries.IssueCommentSummary.from_body(event.body)
        assert comment is not None
        return await describe_linear_comment(comment)


@workflows.workflow.define(name="test-triggered-block-actions-workflow")
class TriggeredBlockActionsWorkflow:
    @workflows.workflow.entrypoint
    async def run(self, event: slack.BlockActions) -> str:
        return event.body.actions[0].action_id or ""


_BLOCK_ACTIONS_FORM = {
    "method": "POST",
    "headers": {"content-type": "application/x-www-form-urlencoded"},
    "query_params": {},
    "body": None,
    "raw_body": urlencode(
        {
            "payload": json.dumps(
                {"type": "block_actions", "user": {"id": "U1"}, "actions": [{"type": "button", "action_id": "approve"}]}
            )
        }
    ),
}


class TestTriggeredWorkflow:
    @pytest.mark.parametrize("workflow", [TriggeredWorkflow, TriggeredGithubWorkflow])
    def test_registered_input_schema_accepts_api_payload(
        self, workflow: type, github_push_input: dict[str, Any]
    ) -> None:
        validator = Draft202012Validator(get_workflow_definition(workflow).input_schema)

        assert list(validator.iter_errors(github_push_input)) == []

    def test_provider_input_schema_accepts_events_without_dedicated_model(self) -> None:
        validator = Draft202012Validator(get_workflow_definition(TriggeredGithubWorkflow).input_schema)
        payload = {"method": "POST", "headers": {"x-github-event": "workflow_run"}, "body": None, "raw_body": "x"}

        assert list(validator.iter_errors(payload)) == []

    async def test_runs_with_api_payload(self, temporal_env: Any, github_push_input: dict[str, Any]) -> None:
        async with create_test_worker(temporal_env, workflows=[TriggeredWorkflow], activities=[]):
            result = await temporal_env.client.execute_workflow(
                "test-triggered-workflow",
                github_push_input,
                id="test-triggered-workflow",
                task_queue="test-task-queue",
            )

        assert result["result"] == {"event_type": "push", "body": github_push_input["body"]}

    @pytest.mark.parametrize(
        ("headers", "expected"),
        [
            ({"x-github-event": "push"}, "push to Codertocat/Hello-World"),
            ({"x-github-event": "workflow_run"}, "EventReceived"),
        ],
    )
    async def test_entrypoint_receives_provider_event(
        self, temporal_env: Any, github_push_input: dict[str, Any], headers: dict[str, str], expected: str
    ) -> None:
        async with create_test_worker(temporal_env, workflows=[TriggeredGithubWorkflow], activities=[]):
            result = await temporal_env.client.execute_workflow(
                "test-triggered-github-workflow",
                {**github_push_input, "headers": headers},
                id=f"test-triggered-github-workflow-{headers['x-github-event']}",
                task_queue="test-task-queue",
            )

        assert result["result"] == expected

    async def test_event_class_entrypoint(self, temporal_env: Any, github_push_input: dict[str, Any]) -> None:
        async with create_test_worker(
            temporal_env, workflows=[TriggeredPushWorkflow], activities=[describe_github_event]
        ):
            result = await temporal_env.client.execute_workflow(
                "test-triggered-push-workflow",
                github_push_input,
                id="test-triggered-push-workflow",
                task_queue="test-task-queue",
            )

        assert result["result"] == "Push to Codertocat/Hello-World"

    async def test_event_class_entrypoint_rejects_other_events(
        self, temporal_env: Any, github_push_input: dict[str, Any]
    ) -> None:
        payload = {**github_push_input, "headers": {"x-github-event": "workflow_run"}}
        validator = Draft202012Validator(get_workflow_definition(TriggeredPushWorkflow).input_schema)
        # The API starts the workflow: the mismatch surfaces on the worker, in an execution that can be inspected.
        assert list(validator.iter_errors(payload)) == []

        async with create_test_worker(
            temporal_env, workflows=[TriggeredPushWorkflow], activities=[describe_github_event]
        ):
            handle = await temporal_env.client.start_workflow(
                "test-triggered-push-workflow",
                payload,
                id="test-triggered-push-workflow-other-event",
                task_queue="test-task-queue",
            )
            try:
                failure = await asyncio.wait_for(_first_workflow_task_failure(handle), timeout=30)
            finally:
                await handle.terminate()

        assert "Expected Push, got EventReceived" in failure

    async def test_summary_passed_to_an_activity(
        self, temporal_env: Any, github_body: Callable[[str], dict[str, Any]]
    ) -> None:
        body = github_body("pull_request_review_comment_created")
        payload = {"method": "POST", "headers": {"x-github-event": "pull_request_review_comment"}, "body": body}

        async with create_test_worker(
            temporal_env, workflows=[TriggeredReviewCommentWorkflow], activities=[describe_comment]
        ):
            result = await temporal_env.client.execute_workflow(
                "test-triggered-review-comment-workflow",
                payload,
                id="test-triggered-review-comment-workflow",
                task_queue="test-task-queue",
            )

        assert result["result"] == "PullRequestCommentSummary: review_comment by Codertocat on README.md:265"

    async def test_linear_summary_passed_to_an_activity(
        self, temporal_env: Any, linear_body: Callable[[str], dict[str, Any]]
    ) -> None:
        payload = {"method": "POST", "headers": {}, "body": linear_body("comment_create")}

        async with create_test_worker(
            temporal_env, workflows=[TriggeredLinearCommentWorkflow], activities=[describe_linear_comment]
        ):
            result = await temporal_env.client.execute_workflow(
                "test-triggered-linear-comment-workflow",
                payload,
                id="test-triggered-linear-comment-workflow",
                task_queue="test-task-queue",
            )

        assert result["result"] == (
            "IssueCommentSummary: 2174add1-f7c8-44e3-bbf3-2d60b5ea8bc9"
            " by aacdca22-6266-4c0a-ab3c-8fa70a26765c on LIN-1778"
        )

    async def test_form_encoded_event_class_entrypoint(self, temporal_env: Any) -> None:
        validator = Draft202012Validator(get_workflow_definition(TriggeredBlockActionsWorkflow).input_schema)
        assert list(validator.iter_errors(_BLOCK_ACTIONS_FORM)) == []

        async with create_test_worker(temporal_env, workflows=[TriggeredBlockActionsWorkflow], activities=[]):
            result = await temporal_env.client.execute_workflow(
                "test-triggered-block-actions-workflow",
                _BLOCK_ACTIONS_FORM,
                id="test-triggered-block-actions-workflow",
                task_queue="test-task-queue",
            )

        assert result["result"] == "approve"


async def _first_workflow_task_failure(handle: WorkflowHandle[Any, Any]) -> str:
    # Like any workflow-level error, an input that doesn't match the entrypoint type fails the workflow task, which
    # Temporal retries, rather than the workflow.
    while True:
        async for event in handle.fetch_history_events():
            if event.event_type == EventType.EVENT_TYPE_WORKFLOW_TASK_FAILED:
                return str(event.workflow_task_failed_event_attributes.failure)
        await asyncio.sleep(0.1)
