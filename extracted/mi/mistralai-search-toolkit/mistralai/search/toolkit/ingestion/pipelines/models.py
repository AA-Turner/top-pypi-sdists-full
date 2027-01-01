from typing import Any

from pydantic import BaseModel, Field

from mistralai.search.toolkit.document import Document
from mistralai.search.toolkit.document.serialization import (
    DocumentTypeRegistry,
    SerializedDocument,
    deserialize_document,
    serialize_document,
)


class ExtractionCheckpoint(BaseModel):
    """Checkpoint data for saving extraction results (e.g. OCR).

    ``document`` is a raw mapping paired with ``document_type``, the concrete class import tag.
    It is deliberately not annotated ``SerializeAsAny[Document]``: that made Pydantic validate the
    payload against the base class on load, and ``Document`` is ``extra="forbid"``, so a checkpoint
    written for a document carrying custom top-level fields failed to parse and silently degraded
    to a cache miss — a re-run of a costly extraction nobody noticed.

    The stable id lives in ``document_type_id``, and ``document_type`` keeps the ``module:QualName``
    form for readers that predate stable ids. Both directions of a rolling upgrade then work: an
    older reader treats a tag without a colon as untagged and would have restored a base
    ``Document`` — a cache hit with the subclass dropped — while extra fields it does not know are
    ignored, so a checkpoint written here still loads there.
    """

    document_path: str
    document_id: str
    document: dict[str, Any]
    # Compat shim for readers that predate stable ids. Retire it once no such reader is deployed:
    # an import path stops resolving the day the class moves, which is what `document_type_id` is
    # for. Nothing in this package reads it unless `document_type_id` is absent.
    document_type: str = ""
    document_type_id: str = ""
    nested_document_type_ids: dict[str, str] = Field(default_factory=dict)
    extractor_type: str
    extractor_config: dict[str, Any] = Field(default_factory=dict)

    @classmethod
    def for_document(
        cls,
        *,
        document_path: str,
        document_id: str,
        document: Document,
        extractor_type: str,
        registry: DocumentTypeRegistry,
        extractor_config: dict[str, Any] | None = None,
    ) -> "ExtractionCheckpoint":
        serialized = serialize_document(document, registry)
        concrete = type(document)
        return cls(
            document_path=document_path,
            document_id=document_id,
            document=serialized.payload,
            document_type=f"{concrete.__module__}:{concrete.__qualname__}",
            document_type_id=serialized.type_id,
            nested_document_type_ids=serialized.nested_type_ids,
            extractor_type=extractor_type,
            extractor_config=extractor_config or {},
        )

    def restored_document(self, registry: DocumentTypeRegistry) -> Document:
        """Return ``document`` as its concrete subclass.

        Anything that stops that propagates, so the caller reports a cache miss and re-extracts.
        There is no partial answer worth giving. Standing in with the base ``Document`` looks like
        a graceful degradation, but it returns a document whose metadata and chunks have quietly
        become their base types — the OCR metadata of a drifted ``OCRDocument`` reappears as plain
        extras — and reports that as a cache hit. A re-extraction costs a call; a downcast document
        flowing on into embedding and indexing costs correctness.
        """
        # The stable id when there is one; the import path is what a checkpoint written before
        # stable ids carries, and `resolve` still accepts that form.
        type_id = self.document_type_id or self.document_type
        if not type_id:
            # Written before the type tag existed. There is no subclass to restore, so this is a
            # plain base document rather than a degradation.
            return Document.model_validate(self.document)

        return deserialize_document(
            SerializedDocument(
                type_id=type_id,
                payload=self.document,
                nested_type_ids=self.nested_document_type_ids,
            ),
            registry,
        )
