"""Check that a configured action server is reachable before a test run."""

from urllib.parse import urlparse

import requests
import structlog

from rasa.core.config.available_endpoints import AvailableEndpoints
from rasa.shared.exceptions import RasaException
from rasa.utils.url_tools import UrlSchema, get_url_schema, strip_url_credentials

structlogger = structlog.get_logger()

_EVENT = "action_server_health.action_server_is_reachable"


def action_server_is_reachable(
    endpoints: AvailableEndpoints, runner: str = "e2e_test_runner"
) -> None:
    """Fail the run when a configured action server does not respond.

    An HTTP or HTTPS URL is checked with ``GET /health``. A ``grpc://`` URL is
    checked with the action server's gRPC health service. ``actions_module``
    and a missing URL skip the check.

    Args:
        endpoints: Endpoint configuration for the test run.
        runner: Which test runner asked for the check. Included in the debug log.
    """
    if not endpoints.action:
        structlogger.debug(
            _EVENT,
            runner=runner,
            message="No action endpoint configured. Skipping the health check "
            "of the action server.",
        )
        return

    if endpoints.action.actions_module:
        structlogger.debug(
            _EVENT,
            runner=runner,
            message="Rasa server is configured to run custom actions directly. "
            "Skipping the health check of the action server.",
        )
        return

    action_url = endpoints.action.url
    if not action_url:
        structlogger.debug(
            _EVENT,
            runner=runner,
            message="Action endpoint URL is not defined in the endpoint "
            "configuration.",
        )
        return

    # The gRPC action server exposes grpc.health.v1.Health, not HTTP /health.
    # requests.get on a grpc:// URL raises InvalidSchema and aborts the run.
    if get_url_schema(action_url) == UrlSchema.GRPC:
        _grpc_action_server_is_reachable(endpoints, action_url, runner)
        return

    safe_url = strip_url_credentials(action_url)
    structlogger.debug(
        _EVENT,
        runner=runner,
        message="Detected action URL in the endpoint configuration.\n"
        f"Action Server URL: {safe_url}\n"
        "Sending a health request to the action endpoint.",
    )
    health_url = urlparse(action_url)._replace(path="/health").geturl()
    try:
        response = requests.get(health_url, timeout=3)
    except requests.exceptions.ConnectionError as error:
        raise RasaException(
            "Action endpoint could not be reached. "
            "Actions server URL is defined in your endpoint configuration as "
            f"'{safe_url}'.\n"
            "Please make sure your action server is running and properly "
            "configured. Since running tests without a action server may "
            f"lead to unpredictable results.\n{error}"
        ) from error

    if response.status_code != 200:
        raise RasaException(
            "Action endpoint is responding, but health status responded with "
            f"code {response.status_code}. Make sure your action server"
            " is properly configured and that the '/health' endpoint is available."
        )

    structlogger.debug(
        _EVENT,
        runner=runner,
        message="Action endpoint has responded successfully.\n"
        f"Response message: {response.text}\n"
        f"Response status code: {response.status_code}.",
    )


def _grpc_action_server_is_reachable(
    endpoints: AvailableEndpoints, action_url: str, runner: str
) -> None:
    """Call the action server's gRPC health service."""
    import grpc

    from rasa.core.actions.grpc_custom_action_executor import GRPCCustomActionExecutor

    action_endpoint = endpoints.action
    if action_endpoint is None:
        return

    safe_url = strip_url_credentials(action_url)
    structlogger.debug(
        _EVENT,
        runner=runner,
        message="Detected a gRPC action URL in the endpoint configuration.\n"
        f"Action Server URL: {safe_url}\n"
        "Sending a gRPC health check to the action endpoint.",
    )
    try:
        GRPCCustomActionExecutor("", action_endpoint).check_health(timeout=3)
    except grpc.RpcError as error:
        raise RasaException(
            "Action endpoint could not be reached. "
            "Actions server URL is defined in your endpoint configuration as "
            f"'{safe_url}'.\n"
            "Please make sure your action server is running and properly "
            "configured. Since running tests without a action server may "
            f"lead to unpredictable results.\n{error}"
        ) from error
