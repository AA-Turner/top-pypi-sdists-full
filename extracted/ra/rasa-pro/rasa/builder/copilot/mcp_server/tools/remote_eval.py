"""Run ``evaluate_agent`` against a Studio deployment served by the model service.

The builder does not host the agent it edits. Studio trains it and the model
service serves it, so the Copilot evaluates that deployment through the model
service's forwarding routes, authenticated with Studio's relay token.
"""

import asyncio
import re
from contextlib import asynccontextmanager
from typing import (
    Any,
    AsyncIterator,
    Awaitable,
    Callable,
    Dict,
    Mapping,
    Optional,
    Tuple,
)

import structlog
from pydantic import BaseModel, ConfigDict, SecretStr

from rasa.builder.copilot.deployment import (
    commits_missing_from_head as commits_missing_from_head,
)
from rasa.builder.copilot.deployment import deployed_commit as deployed_commit
from rasa.builder.copilot.deployment import (
    has_uncommitted_changes as has_uncommitted_changes,
)
from rasa.builder.copilot.deployment import (
    undeployed_commit_count as undeployed_commit_count,
)
from rasa.builder.copilot.mcp_server.constants import (
    MCP_META_DEPLOYMENT_ID,
    MCP_META_MODEL_SERVICE_AUTHORIZATION,
)
from rasa.builder.runtime.client import DeploymentClient, RuntimeClient
from rasa.builder.runtime.errors import (
    DeploymentNotFound,
    RuntimeAuthError,
    RuntimeClientError,
)
from rasa.shared.exceptions import RasaException

structlogger = structlog.get_logger()

_DEPLOYMENT_ID_PATTERN = re.compile(r"[A-Za-z0-9._-]{1,255}")

# Keyed by agent and branch: each branch of an agent runs its own evaluation job.
_BatchKey = Tuple[str, str]
_batches: Dict[_BatchKey, "RemoteEvalBatch"] = {}


class RemoteEvalError(RasaException):
    """The deployment cannot be evaluated; the message is safe to show the user."""


class RemoteEvalConnection(BaseModel):
    """Where a Studio deployment is reached, and the credential to reach it.

    ``authorization`` is a ``SecretStr`` so the bearer never appears in a repr
    or log line of this object.
    """

    model_config = ConfigDict(frozen=True)

    agent_id: str
    branch: str
    deployment_id: str
    model_service_url: str
    authorization: SecretStr

    @property
    def base_url(self) -> str:
        """Return the URL under which the model service serves the deployment."""
        return f"{self.model_service_url.rstrip('/')}/bot/{self.deployment_id}"


def remote_eval_connection_from_meta(
    meta: Mapping[str, Any],
    agent_id: str,
    branch: str,
    model_service_url: Optional[str],
) -> Optional[RemoteEvalConnection]:
    """Return the deployment an ``evaluate_agent`` call targets, if it names one.

    Args:
        meta: The tool call's ``_meta`` fields.
        agent_id: The agent the call acts on, already validated.
        branch: The branch of the agent the call evaluates. Its batch is kept
            apart from those of the agent's other branches.
        model_service_url: Base URL of the model service including its path
            prefix (e.g. ``http://localhost:8000/modelservice``), if
            configured.

    Returns:
        None when the call names no deployment: it then evaluates the local
        Rasa server, as before.

    Raises:
        RemoteEvalError: If the call names a deployment but it cannot be used:
            the model service is not configured, the credential is missing, or
            the deployment belongs to another agent.
    """
    deployment_id = meta.get(MCP_META_DEPLOYMENT_ID)
    if deployment_id is None:
        return None
    authorization = meta.get(MCP_META_MODEL_SERVICE_AUTHORIZATION)
    if not model_service_url:
        raise RemoteEvalError(
            "Evaluations against a Studio deployment are not configured on "
            "this server (MODEL_SERVICE_URL is not set)."
        )
    if not isinstance(authorization, str) or not authorization:
        raise RemoteEvalError(
            "The request named a deployment but carried no Studio session."
        )
    if not isinstance(deployment_id, str) or not _DEPLOYMENT_ID_PATTERN.fullmatch(
        deployment_id
    ):
        raise RemoteEvalError("The deployment id is not valid.")
    # Every deployment id of a project starts with its project id, which is the
    # agent id. The check keeps one agent's evaluation off another agent's
    # deployment.
    if not deployment_id.startswith(f"{agent_id}-"):
        raise RemoteEvalError(
            f"Deployment '{deployment_id}' does not belong to this agent."
        )

    return RemoteEvalConnection(
        agent_id=agent_id,
        branch=branch,
        deployment_id=deployment_id,
        model_service_url=model_service_url,
        authorization=SecretStr(authorization),
    )


async def check_deployment_running(connection: RemoteEvalConnection) -> None:
    """Fail fast, with a message the user can act on, if the agent is not running.

    Raises:
        RemoteEvalError: If the deployment is not running or cannot be reached.
        RasaServerAuthError: If the model service rejects the session.
    """
    try:
        async with RuntimeClient(
            connection.model_service_url, connection.authorization
        ) as client:
            await client.deployment(connection.deployment_id).check_running()
    except DeploymentNotFound as exc:
        raise RemoteEvalError(
            f"Deployment '{connection.deployment_id}' is not running. "
            "Deploy the agent from Agent Preview in Studio, then try again."
        ) from exc
    except RuntimeAuthError:
        raise
    except RuntimeClientError as exc:
        structlogger.warning(
            "evaluate_agent.remote.deployment_check_failed",
            deployment_id=connection.deployment_id,
            error_type=type(exc).__name__,
        )
        raise RemoteEvalError(
            f"Could not reach deployment '{connection.deployment_id}' through "
            "the model service."
        ) from exc


@asynccontextmanager
async def open_agent_server(
    rasa_server_url: str, remote: Optional[RemoteEvalConnection]
) -> AsyncIterator[DeploymentClient]:
    """Yield a client for the agent an evaluation runs against.

    That is the Studio deployment behind the model service when ``remote`` is
    given, and the Rasa server at ``rasa_server_url`` otherwise. Only the model
    service gets the relay token.
    """
    if remote is None:
        async with RuntimeClient(None, None) as client:
            yield client.local_server(rasa_server_url)
        return
    async with RuntimeClient(remote.model_service_url, remote.authorization) as client:
        yield client.deployment(remote.deployment_id)


class RemoteEvalBatch:
    """An evaluation batch running in the background against a deployment.

    ``evaluate_agent`` starts it and returns at once, and
    ``get_evaluation_status`` reads it. One MCP request may not outlive the
    Copilot's per-request limit, and a batch runs for minutes.
    """

    def __init__(
        self,
        experiment_timestamp: str,
        deployment_id: str,
        runs_total: int,
        run: Callable[[Callable[[], None]], Awaitable[Any]],
    ) -> None:
        """Start ``run`` as a task, handing it the callback that counts runs."""
        self.experiment_timestamp = experiment_timestamp
        self.deployment_id = deployment_id
        self.runs_total = runs_total
        self.runs_done = 0
        self.task: "asyncio.Task[Any]" = asyncio.create_task(
            run(self._record_run_finished)
        )

    @property
    def is_running(self) -> bool:
        """Return whether the batch is still in progress."""
        return not self.task.done()

    async def wait(self, timeout_s: float) -> None:
        """Wait up to ``timeout_s`` for the batch to finish.

        Never cancels the batch: neither the timeout nor a cancelled caller
        stops it, so a later status call can still collect the result.
        """
        await asyncio.wait({self.task}, timeout=timeout_s)

    def _record_run_finished(self) -> None:
        self.runs_done += 1


def start_batch(
    agent_id: str,
    branch: str,
    experiment_timestamp: str,
    deployment_id: str,
    runs_total: int,
    run: Callable[[Callable[[], None]], Awaitable[Any]],
) -> RemoteEvalBatch:
    """Start an evaluation batch on one branch of an agent, one at a time.

    Each branch of an agent holds its own batch, so evaluations of two
    branches run side by side. The finished batch stays registered until its
    branch starts another, so its result can be read again. That keeps the
    registry at one entry per branch.

    Raises:
        RemoteEvalError: If the branch already has a batch in progress.
    """
    current = _batches.get((agent_id, branch))
    if current is not None and current.is_running:
        raise RemoteEvalError(
            "An evaluation is already running for this agent on branch "
            f"'{branch}' (experiment {current.experiment_timestamp}). Check it "
            "with get_evaluation_status, or wait for it to finish."
        )
    batch = RemoteEvalBatch(experiment_timestamp, deployment_id, runs_total, run)
    _batches[(agent_id, branch)] = batch
    return batch


def find_batch(
    agent_id: str, branch: str, experiment_timestamp: str
) -> Optional[RemoteEvalBatch]:
    """Return the branch's batch for ``experiment_timestamp``, if it is known."""
    batch = _batches.get((agent_id, branch))
    if batch is None or batch.experiment_timestamp != experiment_timestamp:
        return None
    return batch
