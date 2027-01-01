"""Agent, commit and kind that a caller attaches to a training or deployment."""

from enum import Enum
from typing import Any, Dict, Mapping, Optional

from pydantic import BaseModel, ConfigDict, Field, ValidationError

AGENT_FIELD = "agent"
COMMIT_FIELD = "commit"
KIND_FIELD = "kind"
DEPLOYMENT_METADATA_FIELDS = (AGENT_FIELD, COMMIT_FIELD, KIND_FIELD)

_AGENT_PATTERN = r"^[A-Za-z0-9._-]{1,255}$"
_COMMIT_PATTERN = r"^[0-9a-f]{7,64}$"


class DeploymentKind(str, Enum):
    """Who a deployment was started for."""

    PREVIEW = "preview"
    COPILOT = "copilot"


_EXPECTED_VALUE_BY_FIELD = {
    AGENT_FIELD: "1 to 255 letters, digits, '.', '_' or '-'",
    COMMIT_FIELD: "7 to 64 lowercase hexadecimal characters",
    KIND_FIELD: "one of " + ", ".join(kind.value for kind in DeploymentKind),
}


class DeploymentMetadata(BaseModel):
    """Identify which agent, commit and kind a training or deployment belongs to.

    Every field is optional. A field the caller did not send stays ``None``;
    the model service never derives it from the training or deployment id.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    agent: Optional[str] = Field(default=None, pattern=_AGENT_PATTERN)
    commit: Optional[str] = Field(default=None, pattern=_COMMIT_PATTERN)
    kind: Optional[DeploymentKind] = None

    def updated_with(self, sent: "DeploymentMetadata") -> "DeploymentMetadata":
        """Return a copy with the fields that ``sent`` has a value for replaced.

        A field that ``sent`` leaves ``None`` keeps its current value, so a
        caller that sends only ``commit`` does not clear ``agent`` or ``kind``.

        Args:
            sent: Metadata parsed from a request. ``None`` means not sent.

        Returns:
            The merged metadata. ``self`` is not changed.
        """
        return self.model_copy(update=sent.model_dump(exclude_none=True))


class InvalidDeploymentMetadataError(ValueError):
    """Raised when a request carries a malformed agent, commit or kind."""

    def __init__(self, field_name: str) -> None:
        """Create the error for the field that failed validation.

        Args:
            field_name: Name of the request field that holds the bad value.
        """
        self.field_name = field_name
        super().__init__(
            f"Invalid '{field_name}': expected "
            f"{_EXPECTED_VALUE_BY_FIELD[field_name]}."
        )


def parse_deployment_metadata(
    request_fields: Mapping[str, Any],
) -> Optional[DeploymentMetadata]:
    """Read the deployment metadata fields from a request body or form.

    A field that is missing, ``null`` or an empty string counts as not sent,
    so multipart forms with blank fields behave like JSON bodies without them.

    Args:
        request_fields: The JSON body or multipart form of the request.

    Returns:
        The parsed metadata, or ``None`` when the request sent none of the
        fields. ``None`` lets a caller tell "no metadata" apart from
        "metadata with every field empty".

    Raises:
        InvalidDeploymentMetadataError: If a sent field has a malformed value.
    """
    sent_fields: Dict[str, Any] = {}
    for field_name in DEPLOYMENT_METADATA_FIELDS:
        value = request_fields.get(field_name)
        if value is not None and value != "":
            sent_fields[field_name] = value
    if not sent_fields:
        return None

    try:
        return DeploymentMetadata.model_validate(sent_fields)
    except ValidationError as exc:
        first_bad_field = str(exc.errors()[0]["loc"][0])
        raise InvalidDeploymentMetadataError(first_bad_field) from exc
