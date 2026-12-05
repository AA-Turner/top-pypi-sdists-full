"""Materialize Registry skills linked in a message (``skill://mistral/<id>``) into the Session's sandbox.

Each call reads the skill's active version, the one its ``main`` alias names (its newest version when
it has none), from the AI Registry as the session user, so a skill that is not shared with that user
is refused even when a copy exists. Nothing is kept between calls.

A copy is keyed by the skill version, under ``/linked-skills/<id>/<version>/<name>/``: a root and its
subagents, which share one sandbox, share each copy; a later call after the author publishes a new
version copies that version into its own folder, and leaves the earlier copy as it is. The write
carries the version's metadata only; the sandbox write activity downloads the files as the session user.
"""

import posixpath
from typing import override
from uuid import UUID

from pydantic import ValidationError
from temporalio.exceptions import is_cancelled_exception

from mistralai.vibe.harness.runtime.logging import get_logger
from mistralai.vibe.harness.runtime.sandbox import register_file_resolver
from mistralai.vibe_agents.sdk.assembly import registry_skills, sandbox_skills
from mistralai.vibe_agents.sdk.assembly.skill_files import SkillProvisioningError
from mistralai.vibe_agents.sdk.authoring import contracts
from mistralai.vibe_agents.sdk.authoring.contracts import ToolCallbackContext
from mistralai.vibe_agents.sdk.resources.handler import RETRY_LATER, ResourceHandler
from mistralai.vibe_agents.sdk.resources.models import (
    MountMode,
    Mountpoint,
    ResourceError,
    ResourceMaterializeResult,
)
from mistralai.vibe_agents.session_workflow.skills import skill_id_from_uri
from mistralai.workflows.exceptions import WorkflowError

logger = get_logger(__name__)

LINKED_SKILLS_ROOT = "/linked-skills"
"""The sandbox namespace linked skills are written under, ``<root>/<id>/<version>/<name>``; drivers may relocate it."""

_NOT_SHARED = "No skill has this URI, or it is not shared with the user of this session. Tell the user."
_NOT_AS_USER = "This agent cannot read skills as the user of this session."
_UNAVAILABLE = f"The skill registry is unavailable. {RETRY_LATER}"
_UNEXPECTED = f"The skill registry gave an unexpected answer. {RETRY_LATER}"


class SkillResourceHandler(ResourceHandler):
    """Copy the Registry skill a ``skill://mistral/<id>`` link names, read-only, and return its ``SKILL.md``.

    Also serves the deprecated ``mistral-skill://<id>`` form. A ``skill://`` URI of another namespace,
    such as a skill an MCP server serves, is not one of its links.
    """

    name = "skill"
    resource = "a skill"
    example_uri = "skill://mistral/<id>"
    item = "skill"
    usage_hint = (
        "For a skill (skill://mistral/<id>), path is its SKILL.md: read it and follow it before you start the task; "
        "the skill's other files are in the same folder."
    )

    def __init__(self, resolver: sandbox_skills.SkillFileResolver | None = None) -> None:
        self._resolver = resolver

    @override
    def register_file_resolver(self) -> None:
        register_skill_file_resolver()

    @override
    def match(self, uri: str) -> bool:
        try:
            return skill_id_from_uri(uri) is not None
        except ValueError:
            # A malformed link of its own forms: the handler tells the model the form to use.
            return True

    @override
    async def materialize_resource(self, uri: str, ctx: ToolCallbackContext) -> ResourceMaterializeResult:
        skill_id = _skill_id(uri)
        sandbox = self._sandbox(ctx)
        resolver = self._resolver or _worker_resolver()
        entry = await _read_skill(resolver, skill_id)
        copy = await self._copy(
            sandbox,
            sandbox_skills.linked_skill_source(entry, resolver=resolver.name),
            root=LINKED_SKILLS_ROOT,
            cache_key=sandbox_skills.linked_skill_directory(entry),
        )
        return ResourceMaterializeResult(
            uri=uri,
            path=posixpath.join(copy.root, contracts.SKILL_ENTRY_FILE),
            mountpoint=Mountpoint(mode=MountMode.READ_ONLY),
        )


def register_skill_file_resolver() -> None:
    """Let every sandbox driver in this worker resolve linked skills; registering again does nothing."""

    resolver = _worker_resolver()
    register_file_resolver(resolver.name, resolver)


def _worker_resolver() -> sandbox_skills.SkillFileResolver:
    from mistralai.vibe_agents.sdk.app.worker import skills as worker_skills  # noqa: PLC0415

    return worker_skills.skill_file_resolver()


def _skill_id(uri: str) -> UUID:
    try:
        skill_id = skill_id_from_uri(uri)
    except ValueError:
        skill_id = None
    if skill_id is None:
        raise ResourceError(f"{uri!r} is not a skill link. Use the URI from the message, such as skill://mistral/<id>.")
    return skill_id


async def _read_skill(
    resolver: sandbox_skills.SkillFileResolver, skill_id: UUID
) -> registry_skills.RegistrySkillCatalogEntry:
    """Read the skill's active version as the session user.

    Logs only the skill id and the error type: an error's text can carry a URL or the Registry's answer.
    """

    try:
        entry = await resolver.pin_requested(skill_id)
    except (SkillProvisioningError, ValidationError, ValueError) as error:
        _warn(skill_id, error)
        raise ResourceError(_UNEXPECTED) from None
    except WorkflowError as error:
        _warn(skill_id, error)
        # Workflows refused the credential exchange, or this execution acts for no user: retrying cannot help.
        raise ResourceError(_NOT_AS_USER if error.non_retryable else _UNAVAILABLE) from None
    except Exception as error:
        if is_cancelled_exception(error):
            raise
        _warn(skill_id, error)
        raise ResourceError(_UNAVAILABLE) from None
    if entry is None:
        raise ResourceError(_NOT_SHARED)
    return entry


def _warn(skill_id: UUID, error: Exception) -> None:
    logger.warning("agents_sdk linked skill read failed", skill_id=str(skill_id), reason=type(error).__name__)


__all__ = [
    "LINKED_SKILLS_ROOT",
    "SkillResourceHandler",
    "register_skill_file_resolver",
]
