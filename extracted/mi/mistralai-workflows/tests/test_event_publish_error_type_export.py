from http import HTTPStatus

import httpx
import pytest
from temporalio.exceptions import ApplicationError

import mistralai.workflows as workflows
from mistralai.workflows import EVENT_PUBLISH_FAILED_ERROR_TYPE
from mistralai.workflows.core._events.event_context import EventContext
from mistralai.workflows.core._events.event_route_publisher import EventRoutePublisher

from .utils import create_http_test_worker_client, create_test_workflow_event


class TestEventPublishFailedErrorTypeExport:
    def test_error_type_is_exported_from_the_public_api(self) -> None:
        assert workflows.EVENT_PUBLISH_FAILED_ERROR_TYPE is EVENT_PUBLISH_FAILED_ERROR_TYPE
        assert "EVENT_PUBLISH_FAILED_ERROR_TYPE" in workflows.__all__

    def test_error_type_matches_the_documented_failure_name(self) -> None:
        assert EVENT_PUBLISH_FAILED_ERROR_TYPE == "WorkflowEventPublishFailed"

    @pytest.mark.asyncio
    async def test_permanent_publish_failure_is_catchable_with_the_exported_type(self) -> None:
        # Drive a real publisher over a mocked HTTP transport, the same failure
        # path production code takes (EventRoutePublisher -> worker client
        # SDKError), so the raised error type is the one users catch.
        async def respond_with_bad_request(request: httpx.Request) -> httpx.Response:
            if request.url.path == "/v2/workflows/workers/event-route-token":
                return httpx.Response(
                    HTTPStatus.OK,
                    json={"route_token": "route-token-1", "expires_in_seconds": 60},
                    request=request,
                )
            return httpx.Response(
                HTTPStatus.BAD_REQUEST,
                json={"detail": "invalid event"},
                request=request,
            )

        worker_client = create_http_test_worker_client(httpx.MockTransport(respond_with_bad_request))
        async with worker_client, EventContext(EventRoutePublisher(worker_client)) as context:
            with pytest.raises(ApplicationError, match="HTTP 400") as exc_info:
                await context.publish_event(create_test_workflow_event())

        assert exc_info.value.type == EVENT_PUBLISH_FAILED_ERROR_TYPE
        assert exc_info.value.non_retryable
