# Python internals
import json
from collections.abc import Iterator
from contextlib import contextmanager
from enum import Enum
from typing import Optional

# Other libraries
import httpx

# Current package
from dlthub_dlt_shim import DltException
from dlthub_dlt_shim.workspace import WorkspaceException, active
from dlthub_sdk.errors import (
    ConnectionFailed as SdkConnectionFailed,
    DataplaneTokenRejected as SdkDataplaneTokenRejected,
    DlthubError,
    NotAuthenticated as SdkNotAuthenticated,
    NotAuthorized as SdkNotAuthorized,
    TransportTimeout as SdkTransportTimeout,
    WaitTimeout as SdkWaitTimeout,
)


class ErrorCode(str, Enum):
    """The runtime error codes that the CLI branches on."""

    REGION_REQUIRED = "region_required"
    WORKSPACE_LIMIT_REACHED = "workspace_limit_reached"


class RuntimeClientException(DltException):
    """Base for runtime CLI domain errors."""


class RuntimeNotAuthenticated(RuntimeClientException):
    """No valid token locally OR API rejected with 401."""


class ApiKeyInvalid(RuntimeClientException):
    """The API key is not valid.

    It does not subclass `RuntimeNotAuthenticated`, so the login recovery does not
    catch it.
    """

    def __init__(self, detail: Optional[str] = None) -> None:
        base = (
            "Your API key is not valid. Create a new API key, or remove the configured"
            " API key and run `dlthub login`."
        )
        super().__init__(f"{base} ({detail})" if detail else base)


class RuntimeOperationNotAuthorized(WorkspaceException, RuntimeClientException):
    """Authenticated but not authorized for this operation."""


class NoRunsFound(RuntimeClientException):
    """No runs exist for the requested job or workspace."""


class NoJobResult(RuntimeClientException):
    """The run declared no job result."""


class NoRunnableRun(RuntimeClientException):
    """Run is already in a terminal state and cannot be cancelled."""


class WorkspaceNotFound(RuntimeClientException):
    """The workspace ID matches none of the workspaces of the caller."""

    def __init__(self, workspace: str):
        super().__init__(
            f"Workspace ID `{workspace}` is not found among your workspaces."
        )
        self.workspace = workspace


class OrgRegionRequired(RuntimeClientException):
    """The organization has no region, which a new workspace needs.

    Only the owner gets it: an organization without a region cannot invite or add
    members.
    """

    def __init__(self) -> None:
        super().__init__(
            "The organization has no region. Set the region before you create a"
            " workspace."
        )


class WorkspaceLimitReached(RuntimeClientException):
    """Trial organization already has its one workspace besides playgrounds."""

    def __init__(self) -> None:
        super().__init__(
            "Trial organizations can have one workspace besides playgrounds. "
            "To add more, contact our team."
        )


@contextmanager
def handle_client_exceptions(message: Optional[str] = None) -> Iterator[None]:
    """Translate HTTP/network errors, from the SDK or a generated client, to typed ones."""
    message = message or "Error calling the dltHub API"
    try:
        yield
    except RuntimeClientException:
        # Already classified. The catch-all below turns it into a RuntimeError, and
        # the callers lose the type that they recover on.
        raise
    except SdkDataplaneTokenRejected as e:
        # The credential of the caller got this token, so a new login or API key does
        # not help. This clause must come before the `SdkNotAuthenticated` clause.
        raise RuntimeClientException(
            f"{message}. The data plane rejected the access token issued for "
            f"this workspace: {e}"
        ) from e
    except SdkNotAuthenticated as e:
        # Before the `DlthubError` clause, which hides the type that the login recovery
        # needs. An API key has no login to recover with, so it gets `ApiKeyInvalid`.
        if _api_key_configured():
            raise ApiKeyInvalid(str(e)) from e
        raise RuntimeNotAuthenticated(f"{message}. {e}") from e
    except SdkNotAuthorized as e:
        raise RuntimeOperationNotAuthorized(f"{message}. {e}") from e
    except SdkTransportTimeout as e:
        raise TimeoutError(
            f"{message}. The request timed out. Make sure that your network connection"
            " works. Then run the command again."
        ) from e
    except SdkWaitTimeout as e:
        # Not a transport failure: the runtime is still working on it.
        raise TimeoutError(f"{message}. {e}") from e
    except SdkConnectionFailed as e:
        raise ConnectionError(f"{message}. Underlying error: {e}") from e
    except DlthubError as e:
        # The SDK already classified every other failure, and its str() carries the
        # error code and the field reasons of the runtime.
        raise RuntimeClientException(f"{message}. {e}") from e
    except httpx.TimeoutException as e:
        raise TimeoutError(
            f"{message}. The request timed out. Make sure that your network connection"
            " works. Then run the command again."
        ) from e
    except httpx.NetworkError as e:
        # The socket error, for example `[Errno 111] Connection refused`, tells the user
        # what to fix. The wrapped str() shows nothing useful.
        raise ConnectionError(f"{message}. Underlying error: {e}") from e
    except json.JSONDecodeError as e:
        # Malformed server response — programmer-side, not a user error.
        raise RuntimeError(
            "dlt cannot parse the JSON response from the dltHub API. The likely cause"
            " is a server error. Contact support."
        ) from e
    except Exception as e:
        # Any other error is unexpected. A RuntimeError keeps it out of the format of
        # a user-facing CLI error.
        raise RuntimeError(f"{message}. Underlying error: {e}") from e


def _api_key_configured() -> bool:
    """Whether this invocation authenticates with an API key rather than a JWT."""
    try:
        return bool(active().runtime_config.api_key)
    except Exception:
        return False
