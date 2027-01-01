"""Errors raised by the runtime client.

Every message is safe to show the user: none of them carries a credential,
a request header or a URL.
"""

from typing import Optional

from rasa.shared.exceptions import RasaException


class RuntimeClientError(RasaException):
    """A call to the model service or to an agent server failed."""


class RuntimeAuthError(RuntimeClientError):
    """The model service or agent server rejected the credentials (401 or 403).

    Retrying cannot help, so callers should stop rather than retry.
    """

    def __init__(self, status: int) -> None:
        """Create the error for the rejecting HTTP status."""
        self.status = status
        super().__init__(
            f"The agent server rejected the credentials (HTTP {status}). If "
            "this runs from Studio, the session may have expired: reload Studio "
            "and try again."
        )


class DeploymentNotFound(RuntimeClientError):
    """The model service does not know the deployment, or it is not running."""

    def __init__(self, deployment_id: str) -> None:
        """Create the error for the missing deployment."""
        self.deployment_id = deployment_id
        super().__init__(f"Deployment '{deployment_id}' is not running.")


class DeploymentBusy(RuntimeClientError):
    """The model service turned the request away because the agent is busy (429).

    The model service limits how many requests it forwards to one agent at a
    time. The request never reached the agent.
    """

    def __init__(self, deployment_id: Optional[str]) -> None:
        """Create the error for the busy deployment, if one was named."""
        self.deployment_id = deployment_id
        target = f"Deployment '{deployment_id}'" if deployment_id else "The agent"
        super().__init__(
            f"{target} is busy with other requests. Try again in a moment."
        )


class LeaseRefused(RuntimeClientError):
    """The deployment cannot be leased (409): stopped, or not a Copilot deployment."""

    def __init__(self, deployment_id: str) -> None:
        """Create the error for the deployment that cannot be leased."""
        self.deployment_id = deployment_id
        super().__init__(
            f"Deployment '{deployment_id}' cannot be leased: it has stopped or "
            "is not a Copilot deployment."
        )


class RuntimeUnavailable(RuntimeClientError):
    """The server could not be reached, timed out, or failed with a 5xx."""

    def __init__(self, operation: str, status: Optional[int] = None) -> None:
        """Create the error for the failed operation and its status, if any."""
        self.operation = operation
        self.status = status
        reason = f"HTTP {status}" if status is not None else "no response"
        super().__init__(
            f"The agent server is not available for '{operation}' ({reason})."
        )


class RuntimeRequestError(RuntimeClientError):
    """The server refused the request with a 4xx not covered by another error."""

    def __init__(self, operation: str, status: int) -> None:
        """Create the error for the refused operation and its status."""
        self.operation = operation
        self.status = status
        super().__init__(f"The agent server refused '{operation}' (HTTP {status}).")


class InvalidRuntimeResponse(RuntimeClientError):
    """The server answered with a body the client cannot read."""

    def __init__(self, operation: str) -> None:
        """Create the error for the operation whose response was unreadable."""
        self.operation = operation
        super().__init__(
            f"The agent server sent an unexpected response for '{operation}'."
        )
