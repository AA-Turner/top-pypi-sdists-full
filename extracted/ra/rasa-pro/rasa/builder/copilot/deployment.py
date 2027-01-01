"""Deploy a Copilot commit to the model service, held by a session's lease.

The deployment id is ``<agent id>-copilot-<commit sha>``, the id Studio uses for
the same commit, so a request from an older Studio re-arms the builder's
training instead of starting a second one. The model service stops a Copilot
deployment once its last lease is released or expires.

The git helpers below tell how a deployed commit relates to the workspace's
HEAD, so a caller can say when a deployment runs an older agent.
"""

import asyncio
import hashlib
import re
import subprocess
from pathlib import Path, PurePosixPath
from typing import TYPE_CHECKING, Dict, Mapping, Optional

import structlog
from pydantic import BaseModel, ConfigDict, SecretStr

from rasa.builder import config
from rasa.builder.constants import HEADER_MODEL_SERVICE_AUTHORIZATION
from rasa.builder.download import create_bot_project_zip
from rasa.builder.project_generator.project_utils import get_bot_files_from_archive
from rasa.builder.runtime.client import LEASE_HOLDER_PATTERN, RuntimeClient
from rasa.builder.runtime.errors import RuntimeClientError
from rasa.builder.runtime.models import CopilotTrainingRequest
from rasa.e2e_test.constants import EVAL_CONFTEST_DIR
from rasa.shared.exceptions import RasaException

if TYPE_CHECKING:
    from rasa.builder.project_generator import ProjectGenerator

structlogger = structlog.get_logger()

COPILOT_LEASE_HOLDER_PREFIX = "copilot:"
_HASHED_THREAD_ID_LENGTH = 32
_BEARER_PATTERN = re.compile(r"Bearer [A-Za-z0-9._~+/=-]{16,4096}")
# A slow model service costs the caller a deployment, not its reply. The upload's
# own timeout and retries run inside this budget.
DEPLOY_TIMEOUT_S = 30.0
_DEPLOY_TIMEOUT_MESSAGE = (
    "The model service did not answer in time. The deployment may still start."
)
_COPILOT_DEPLOYMENT_COMMIT_PATTERN = re.compile(r"-copilot-([0-9a-f]{7,40})\Z")
# A commit id from the model service reaches git's command line; anything else,
# such as "--output=<file>", would be read as an option.
_COMMIT_ID_PATTERN = re.compile(r"[0-9a-fA-F]{7,64}")
_GIT_TIMEOUT_S = 10
# An evaluation writes its results here before it commits them.
_EVAL_RESULTS_DIR = PurePosixPath(EVAL_CONFTEST_DIR) / "results"


class ModelServiceAccess(BaseModel):
    """The model service URL and Studio's relay token (``Bearer ...``)."""

    model_config = ConfigDict(frozen=True)

    url: str
    authorization: SecretStr


class CopilotDeployment(BaseModel):
    """A Copilot deployment the model service accepted to train and deploy."""

    model_config = ConfigDict(frozen=True)

    deployment_id: str
    commit_sha: str
    lease_holder: Optional[str] = None

    def payload(self, branch: str) -> Dict[str, str]:
        """Return what routes and the ``deployment_requested`` event send Studio."""
        return {
            "deploymentId": self.deployment_id,
            "commitSha": self.commit_sha,
            "branch": branch,
        }


class CopilotDeployError(RasaException):
    """The commit could not be sent to the model service; the message is user-safe."""


class NothingToDeployError(CopilotDeployError):
    """The branch has no commit yet, so there is nothing to deploy."""


def model_service_access_from_headers(
    headers: Mapping[str, str],
) -> Optional[ModelServiceAccess]:
    """Return the model service access, or None without a URL or Bearer token."""
    if not config.MODEL_SERVICE_URL:
        return None
    authorization = headers.get(HEADER_MODEL_SERVICE_AUTHORIZATION)
    if not authorization:
        return None
    if not _BEARER_PATTERN.fullmatch(authorization):
        structlogger.warning(
            "copilot.model_service_access.invalid_authorization",
            authorization_length=len(authorization),
        )
        return None
    return ModelServiceAccess(
        url=config.MODEL_SERVICE_URL, authorization=SecretStr(authorization)
    )


def copilot_deployment_id(agent_id: str, commit_sha: str) -> str:
    """Return the id of the Copilot deployment of ``commit_sha``."""
    return f"{agent_id}-copilot-{commit_sha}"


def copilot_lease_holder(thread_id: str) -> str:
    """Return the lease holder of a thread, hashing ids the model service rejects."""
    holder = f"{COPILOT_LEASE_HOLDER_PREFIX}{thread_id}"
    if thread_id and LEASE_HOLDER_PATTERN.fullmatch(holder):
        return holder
    digest = hashlib.sha256(thread_id.encode("utf-8")).hexdigest()
    return f"{COPILOT_LEASE_HOLDER_PREFIX}{digest[:_HASHED_THREAD_ID_LENGTH]}"


def deployed_commit(deployment_id: str) -> Optional[str]:
    """Return the workspace commit that a Copilot deployment runs.

    A Copilot deployment is named ``<agent>-copilot-<sha>``. Any other
    deployment, such as Studio git training's, names no commit of the
    workspace, so this returns None.
    """
    match = _COPILOT_DEPLOYMENT_COMMIT_PATTERN.search(deployment_id)
    return None if match is None else match[1]


async def undeployed_commit_count(
    project_path: Path, deployment_id: str
) -> Optional[int]:
    """Count workspace commits made after the deployed one.

    Only a Copilot deployment (``<agent>-copilot-<sha>``) names a commit of the
    workspace. For any other deployment, or when git cannot answer, this
    returns None: the caller then names the deployment without a count.
    """
    commit = deployed_commit(deployment_id)
    if commit is None:
        return None
    return await commits_behind_head(project_path, commit)


async def commits_behind_head(project_path: Path, commit: str) -> Optional[int]:
    """Count the workspace's commits on HEAD that *commit* does not contain.

    Returns None when git cannot answer, which includes a commit the workspace
    does not have, or when *commit* is not a commit id.
    """
    if not _is_commit_id(commit):
        return None
    return await asyncio.to_thread(_count_commits, project_path, f"{commit}..HEAD")


async def head_commit(project_path: Path) -> Optional[str]:
    """Return the commit the workspace's HEAD points at, or None without one."""
    return await asyncio.to_thread(_head_commit, project_path)


async def commits_missing_from_head(project_path: Path, commit: str) -> Optional[int]:
    """Count the commits up to *commit* that the workspace's HEAD does not contain.

    A deployment of a commit that HEAD lacks, such as another branch's that
    Studio still shows after the chat switched branches, counts more than zero:
    it runs an agent that is not the branch's. Returns None when git cannot
    answer, which includes a commit the workspace does not have, or when
    *commit* is not a commit id.
    """
    if not _is_commit_id(commit):
        return None
    return await asyncio.to_thread(_count_commits, project_path, f"HEAD..{commit}")


def _is_commit_id(commit: str) -> bool:
    return _COMMIT_ID_PATTERN.fullmatch(commit) is not None


def _head_commit(project_path: Path) -> Optional[str]:
    try:
        completed = subprocess.run(
            ["git", "rev-parse", "--verify", "--quiet", "HEAD"],
            cwd=project_path,
            capture_output=True,
            text=True,
            timeout=_GIT_TIMEOUT_S,
            check=True,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return completed.stdout.strip() or None


def _count_commits(project_path: Path, revision_range: str) -> Optional[int]:
    try:
        completed = subprocess.run(
            ["git", "rev-list", "--count", revision_range],
            cwd=project_path,
            capture_output=True,
            text=True,
            timeout=_GIT_TIMEOUT_S,
            check=True,
        )
        return int(completed.stdout.strip())
    except (OSError, subprocess.SubprocessError, ValueError):
        return None


async def has_uncommitted_changes(project_path: Path) -> Optional[bool]:
    """Tell whether the workspace has edits that no commit holds yet.

    A deployment is built from a commit, so these edits are never part of it.
    The Copilot commits its edits at the end of a turn: one that edits and then
    evaluates in the same turn tests the agent without them. Evaluation results
    are left out, since the batch itself writes them. Returns None when git
    cannot answer.
    """
    return await asyncio.to_thread(_has_uncommitted_changes, project_path)


def _has_uncommitted_changes(project_path: Path) -> Optional[bool]:
    try:
        completed = subprocess.run(
            [
                "git",
                "status",
                "--porcelain",
                "--",
                ".",
                f":(exclude){_EVAL_RESULTS_DIR.as_posix()}",
            ],
            cwd=project_path,
            capture_output=True,
            text=True,
            timeout=_GIT_TIMEOUT_S,
            check=True,
        )
        return bool(completed.stdout.strip())
    except (OSError, subprocess.SubprocessError):
        return None


class CopilotDeployer:
    """Deploys commits of one agent through the model service."""

    def __init__(self, model_service: ModelServiceAccess, agent_id: str) -> None:
        """Create a deployer for ``agent_id``, which is also its Studio project id."""
        self._model_service = model_service
        self._agent_id = agent_id

    async def deploy_commit(
        self,
        project_generator: "ProjectGenerator",
        commit_sha: str,
        lease_holder: Optional[str],
        deadline: Optional[float] = None,
    ) -> CopilotDeployment:
        """Ask the model service to train and deploy ``commit_sha`` under a lease.

        Returns once the training is accepted; the lease moves off the holder's
        older deployment. Gives up after ``DEPLOY_TIMEOUT_S``, or at ``deadline``
        (event loop time) if that comes first.

        Raises:
            NothingToDeployError: If ``commit_sha`` is empty: the branch has no
                commit yet.
            CopilotDeployError: If the commit cannot be read, or the model
                service refuses the training, cannot be reached or does not
                answer in time. After a timeout the training may still start.
        """
        if not commit_sha:
            raise NothingToDeployError("There is no commit to deploy yet.")
        loop = asyncio.get_running_loop()
        give_up_at = loop.time() + DEPLOY_TIMEOUT_S
        if deadline is not None:
            give_up_at = min(give_up_at, deadline)
        try:
            async with asyncio.timeout_at(give_up_at):
                return await self._deploy(project_generator, commit_sha, lease_holder)
        except TimeoutError as exc:
            raise CopilotDeployError(_DEPLOY_TIMEOUT_MESSAGE) from exc

    async def _deploy(
        self,
        project_generator: "ProjectGenerator",
        commit_sha: str,
        lease_holder: Optional[str],
    ) -> CopilotDeployment:
        project_zip = await self._project_zip(project_generator, commit_sha)
        deployment_id = copilot_deployment_id(self._agent_id, commit_sha)
        training = CopilotTrainingRequest(
            deployment_id=deployment_id,
            assistant_id=self._agent_id,
            agent=self._agent_id,
            commit=commit_sha,
            lease_holder=lease_holder,
            project_zip=project_zip,
        )
        try:
            async with RuntimeClient(
                self._model_service.url, self._model_service.authorization
            ) as client:
                await client.start_copilot_training(training)
        except RuntimeClientError as exc:
            raise CopilotDeployError(str(exc)) from exc
        structlogger.info(
            "copilot.deployment.requested",
            deployment_id=deployment_id,
            lease_holder=lease_holder,
        )
        return CopilotDeployment(
            deployment_id=deployment_id,
            commit_sha=commit_sha,
            lease_holder=lease_holder,
        )

    async def _project_zip(
        self, project_generator: "ProjectGenerator", commit_sha: str
    ) -> bytes:
        """Zip the project files of ``commit_sha``, as Studio's download does."""
        try:
            archive = await project_generator.git_service.archive_commit(commit_sha)
        except subprocess.CalledProcessError as exc:
            raise CopilotDeployError(
                f"Commit '{commit_sha}' could not be read for deployment."
            ) from exc
        try:
            bot_files = get_bot_files_from_archive(
                archive, project_generator.project_folder
            )
            return create_bot_project_zip(bot_files, self._agent_id)
        except Exception as exc:
            raise CopilotDeployError(
                f"Commit '{commit_sha}' could not be packed for deployment."
            ) from exc
