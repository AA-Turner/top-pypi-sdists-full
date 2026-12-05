"""Session workflow skill request types.

A user message can link a Registry skill as a ``resource_link`` whose URI names the skill. The
canonical shape is ``skill://mistral/<uuid>``; links written before it use the deprecated
``mistral-skill://<uuid>``. Both name the same skill. A ``skill://`` URI of another namespace,
such as a skill an MCP server serves, is not a Registry skill and stays a plain link.
"""

from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from mistralai.vibe_agents.session_workflow.commands import MessagePartResourceLink

REGISTRY_SKILL_RESOURCE_KIND: Literal["registry_skill"] = "registry_skill"
SKILL_RESOURCE_URI_SCHEME = "skill"
SKILL_RESOURCE_NAMESPACE = "mistral"
SKILL_RESOURCE_LINK_URI_SCHEME = "mistral-skill"
"""The scheme of the deprecated ``mistral-skill://<uuid>`` form, still read until its removal."""
SKILL_RESOURCE_LINK_MIME_TYPE = "application/vnd.mistral.skill"
SKILL_RESOURCE_KIND_ANNOTATION_KEY = "vibe_agents.resource_kind"
SKILL_ID_ANNOTATION_KEY = "vibe_agents.skill_id"

_SKILL_URI_PREFIX = f"{SKILL_RESOURCE_URI_SCHEME}://"
_CANONICAL_PREFIX = f"{_SKILL_URI_PREFIX}{SKILL_RESOURCE_NAMESPACE}/"
_LEGACY_PREFIX = f"{SKILL_RESOURCE_LINK_URI_SCHEME}://"


class RequestedSkillInput(BaseModel):
    """Input model that specifies a registry skill requested for session startup."""

    # Strict on purpose: a request model the control plane validates. Clients read
    # sessions through forward-compatible models (``_internal.wire_models``) instead.
    model_config = ConfigDict(extra="forbid")

    type: Literal["registry_skill"]
    id: UUID
    version: int | None = None


class RegistrySkillResourceLinkAnnotations(BaseModel):
    model_config = ConfigDict(extra="allow", validate_by_alias=True, validate_by_name=True)

    resource_kind: Literal["registry_skill"] = Field(alias=SKILL_RESOURCE_KIND_ANNOTATION_KEY)
    skill_id: UUID = Field(alias=SKILL_ID_ANNOTATION_KEY)


def skill_resource_uri(skill_id: UUID) -> str:
    """Return the canonical ``skill://mistral/<uuid>`` URI of a Registry skill."""
    return f"{_CANONICAL_PREFIX}{skill_id}"


def registry_skill_resource_uri(skill_id: UUID) -> str:
    """Return the deprecated ``mistral-skill://<uuid>`` URI of a Registry skill; see ``skill_resource_uri``."""
    return f"{_LEGACY_PREFIX}{skill_id}"


def skill_id_from_uri(uri: str) -> UUID | None:
    """Return the Registry skill a ``skill://mistral/<uuid>`` or ``mistral-skill://<uuid>`` URI names.

    ``None`` for a URI of another scheme or of another ``skill://`` namespace. A URI of the
    ``mistral`` namespace or of the deprecated scheme that is not exactly one of those forms
    raises ``ValueError``. The id may be upper case.
    """
    if uri.startswith(_SKILL_URI_PREFIX):
        authority = uri.removeprefix(_SKILL_URI_PREFIX).partition("/")[0].partition("?")[0].partition("#")[0]
        if authority != SKILL_RESOURCE_NAMESPACE:
            return None
        return _skill_id(uri, _CANONICAL_PREFIX)
    if uri.startswith(f"{SKILL_RESOURCE_LINK_URI_SCHEME}:"):
        return _skill_id(uri, _LEGACY_PREFIX)
    return None


def skill_id_from_link(uri: str, mime_type: str | None) -> UUID | None:
    """Return the Registry skill a resource link's URI names, as ``skill_id_from_uri`` does.

    The URI alone makes a link a skill link; raise ``ValueError`` when it names a skill but the
    link's MIME type, when present, is not the skill MIME type.
    """
    skill_id = skill_id_from_uri(uri)
    if skill_id is not None and mime_type is not None and mime_type != SKILL_RESOURCE_LINK_MIME_TYPE:
        raise ValueError(
            f"registry skill resource links must use mimeType {SKILL_RESOURCE_LINK_MIME_TYPE!r} when provided"
        )
    return skill_id


def requested_skill_from_resource_link(part: MessagePartResourceLink) -> RequestedSkillInput | None:
    """Return the Registry skill a resource link names, or ``None`` when its URI names none.

    Only the URI makes a link a skill link. Its MIME type, when present, must be the skill MIME
    type, and its registry-skill annotations must name the same skill. A deprecated
    ``mistral-skill://`` link must carry those annotations. Raise ``ValueError`` for a malformed
    skill link.
    """
    skill_id = skill_id_from_link(part.uri, part.mime_type)
    if skill_id is None:
        return None
    legacy = part.uri.startswith(_LEGACY_PREFIX)
    if legacy and part.annotations is None:
        raise ValueError("registry skill resource links require annotations")
    annotations = part.annotations or {}
    # A canonical link needs no annotations, but registry-skill annotations it carries must name its skill.
    if legacy or annotations.keys() & {SKILL_RESOURCE_KIND_ANNOTATION_KEY, SKILL_ID_ANNOTATION_KEY}:
        if RegistrySkillResourceLinkAnnotations.model_validate(annotations).skill_id != skill_id:
            raise ValueError("registry skill resource link URI and annotation skill id must match")
    return RequestedSkillInput(type=REGISTRY_SKILL_RESOURCE_KIND, id=skill_id)


def _skill_id(uri: str, prefix: str) -> UUID:
    value = uri.removeprefix(prefix) if uri.startswith(prefix) else ""
    try:
        skill_id = UUID(value)
    except ValueError:
        skill_id = None
    # ``UUID`` also reads braces, a ``urn:uuid:`` prefix and undashed hex: a skill URI has none of them.
    if skill_id is None or str(skill_id) != value.lower():
        raise ValueError(
            "registry skill resource link URI must have the form skill://mistral/<uuid> or mistral-skill://<uuid>"
        )
    return skill_id


__all__ = [
    "REGISTRY_SKILL_RESOURCE_KIND",
    "SKILL_ID_ANNOTATION_KEY",
    "SKILL_RESOURCE_KIND_ANNOTATION_KEY",
    "SKILL_RESOURCE_LINK_MIME_TYPE",
    "SKILL_RESOURCE_LINK_URI_SCHEME",
    "SKILL_RESOURCE_NAMESPACE",
    "SKILL_RESOURCE_URI_SCHEME",
    "RegistrySkillResourceLinkAnnotations",
    "RequestedSkillInput",
    "registry_skill_resource_uri",
    "requested_skill_from_resource_link",
    "skill_id_from_link",
    "skill_id_from_uri",
    "skill_resource_uri",
]
