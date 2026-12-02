"""The file-transfer contract between connector tools and the Agent Handler backend.

A file-returning tool puts a FileTransferInstruction under FILE_TRANSFER_INSTRUCTION_KEY in
its result instead of the file content. The backend streams the URL into storage and
replaces the instruction with a short-lived download URL before the result reaches the
caller.
"""

from enum import Enum
from typing import Literal, Optional

from pydantic import BaseModel, Field, model_validator

# The key a connector tool returns in place of file content, holding a
# FileTransferInstruction. No leading underscore: Pydantic reserves those for private
# attributes, so a typed model on the tool side could not emit one.
FILE_TRANSFER_INSTRUCTION_KEY = "merge_file_transfer"


class FileTransferAuthorization(str, Enum):
    """Whether the backend must authenticate its fetch of the connector's file.

    Not which scheme — a connector can offer OAuth2 or an API key and the organization
    picks, so the backend chooses the scheme from the credential it resolved.
    """

    # The URL already carries a temporary pass, so the fetch needs no credential —
    # SharePoint's @microsoft.graph.downloadUrl is one.
    NONE = "none"
    # The URL is a plain API endpoint that 401s unauthenticated, so the backend sends
    # the credential resolved for this call. Outlook mail attachments (/$value) are why
    # this exists. Only an OAuth2 bearer works today — an API-key credential has
    # nowhere generic to attach.
    CONNECTOR_CREDENTIAL = "connector_credential"


class FileTransferInstruction(BaseModel):
    """A connector tool's stand-in for file content: where the backend fetches the bytes.

    Never carries a credential. A tool that needs an authenticated fetch names
    the scheme and the backend supplies the token from the credential it already
    resolved for the call, so no secret rides back through the tool result, where
    it would land in the tool-call log.
    """

    url: str = Field(..., description="URL serving the bytes")
    filename: str = Field(..., description="Name to serve the file under")
    content_type: Optional[str] = Field(None, description="MIME type of the file")
    # What the connector claimed before anything is transferred. Only used to reject
    # oversized files early; the real size comes from counting bytes.
    size_bytes: Optional[int] = Field(None, description="File size in bytes, as claimed by the connector")
    authorization: FileTransferAuthorization = Field(
        FileTransferAuthorization.NONE,
        description=(
            "'none' when the URL carries its own capability; 'connector_credential' "
            "when the backend must send the connector's bearer token"
        ),
    )
    response_format: Literal["raw", "json_base64url"] = Field(
        "raw",
        description=(
            "'raw' when the response body is the file itself; 'json_base64url' when the body "
            "is a JSON document with the file's bytes base64url-encoded in one top-level field"
        ),
    )
    json_field: Optional[str] = Field(
        None,
        description=(
            "With response_format='json_base64url', the top-level JSON field holding the "
            "base64url-encoded bytes (Gmail attachments: 'data')"
        ),
    )

    @model_validator(mode="after")
    def check_json_field_matches_response_format(self) -> "FileTransferInstruction":
        # Catch a connector that set one field without the other: naming a field with no
        # JSON envelope to read it from, or an envelope with no field named.
        if self.response_format == "json_base64url" and self.json_field is None:
            raise ValueError("json_field is required when response_format is 'json_base64url'")
        if self.response_format == "raw" and self.json_field is not None:
            raise ValueError("json_field must not be set when response_format is 'raw'")
        return self
