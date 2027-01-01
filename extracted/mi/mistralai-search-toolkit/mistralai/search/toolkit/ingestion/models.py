from typing import Any

from pydantic import BaseModel, ConfigDict, Field, model_validator

from mistralai.search.toolkit.document import SourceId

MIMETYPE_METADATA_KEY = "mimetype"


class File(BaseModel):
    """Represents a file to ingest.

    `path` is an opaque locator used by loaders/extractors. It can be a local path, a blob key,
    or a remote URL (for example a signed URL for OCR).

    `raw` holds the in-memory bytes when available; it can be empty when an extractor is able to
    read from `path` directly (for example OCR via URL).

    `source_id` is the stable identifier extractors stamp onto the produced document/chunks. It
    defaults to `path or name`, but callers can set it explicitly to decouple document identity
    from the storage location (e.g. `"arxiv:1706.03762"`).
    """

    # Default serialisation (utf-8) does not work for binary data.
    model_config = ConfigDict(
        ser_json_bytes="base64",
        val_json_bytes="base64",
        extra="forbid",
        frozen=True,
    )

    path: str = Field(
        description="File location. Can be a local path, a blob key, or a remote URL.",
    )
    name: str = Field(description="Original filename (e.g. 'report.pdf').")
    raw: bytes = Field(
        description="In-memory file bytes. Can be empty when the extractor reads from path directly.",
    )
    source_id: SourceId = Field(
        default=SourceId(""),
        description="Stable source identifier for the document. Defaults to `path or name` when unset.",
    )
    metadata: dict[str, Any] = Field(
        default_factory=dict,
        description="Caller-supplied metadata carried through the pipeline (e.g. mimetype, document_id).",
    )

    @model_validator(mode="before")
    @classmethod
    def _default_source_id(cls, data: Any) -> Any:
        """Default source_id to `path or name` when the caller does not provide one."""
        if isinstance(data, dict) and not data.get("source_id"):
            fallback = data.get("path") or data.get("name")
            if fallback:
                data = {**data, "source_id": fallback}
        return data
