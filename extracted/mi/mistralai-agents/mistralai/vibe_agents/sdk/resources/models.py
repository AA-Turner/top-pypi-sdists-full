"""What the resource tools hand the model: where a resource sits in the sandbox, or why it does not."""

from enum import StrEnum

from pydantic import BaseModel, ConfigDict

from mistralai.vibe_agents.sdk.authoring.tool_errors import ToolError


class ResourceMaterializeResult(BaseModel):
    """The ``materialize_resource`` result: the resource's URI and where its copy is."""

    model_config = ConfigDict(extra="forbid")

    uri: str
    path: str
    """Absolute sandbox path to open with file or shell tools."""
    mountpoint: "Mountpoint"


class ResourceError(ToolError):
    """A resource operation the model is told about, rather than a crash.

    A ``ToolError``: the model gets a failed tool call with this message, whatever
    ``Agent(tool_errors=...)`` says. The message says what happened and what to do, and never carries
    a signed URL or file contents.
    """


class Mountpoint(BaseModel):
    """Access mode of a materialized resource's sandbox copy."""

    model_config = ConfigDict(extra="forbid")

    mode: "MountMode"
    """Whether the copy is meant to be edited."""


class MountMode(StrEnum):
    """Whether the sandbox copy of a resource is meant to be edited."""

    READ_ONLY = "read-only"
    """The sandbox copy is for reading."""
    READ_WRITE = "read-write"
    """The sandbox copy may be edited."""


Mountpoint.model_rebuild()
ResourceMaterializeResult.model_rebuild()


__all__ = ["Mountpoint", "MountMode", "ResourceError", "ResourceMaterializeResult"]
