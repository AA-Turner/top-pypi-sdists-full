"""The declared shape of a Mistral Search Index collection, shared by the app and the wire mapping.

Mirrors the postgres plugin's schema/collection.py: a frozen dataclass that is the single
source of truth for a collection. It produces the wire schema and config the REST API expects,
rather than a SQLAlchemy table.
"""

import re
from dataclasses import dataclass
from typing import Any, cast

from mistralai.search.toolkit.document import Document
from mistralai.search.toolkit.embedding import (
    EmbeddingModel,
    MistralEmbeddingModel,
    MistralEmbeddingPreset,
)
from mistralai.search.toolkit.mistral_search_index.schema.fields import (
    FieldMapping,
    field_mappings,
    field_mappings_from_wire,
)

_IDENTIFIER_RE = re.compile(r"^[a-zA-Z_][a-zA-Z0-9_]*$")
_MAX_IDENTIFIER_LENGTH = 63


def _validate_identifier(name: str) -> None:
    if not name or len(name) > _MAX_IDENTIFIER_LENGTH or not _IDENTIFIER_RE.match(name):
        raise ValueError(
            f"invalid index name {name!r}: must match {_IDENTIFIER_RE.pattern} "
            f"and be at most {_MAX_IDENTIFIER_LENGTH} characters"
        )


def _resolve_embedding_model(
    embedding_model: EmbeddingModel | MistralEmbeddingPreset,
) -> EmbeddingModel:
    if isinstance(embedding_model, MistralEmbeddingPreset):
        return embedding_model.build_embedding_model()
    return embedding_model


@dataclass(frozen=True)
class MistralSearchIndexCollectionSchema:
    """A collection's declared shape: the document model and embedding model.

    The single source of truth for a collection. It produces the wire schema (field
    definitions) and config the Mistral Search Index REST API expects.

    Construct via ``from_document_type`` (for create/update) or ``from_server``
    (for reading from a server response). The ``document_type`` is only present on
    schemas built from a document type; server-rebuilt schemas carry resolved field
    mappings directly.

    Frozen because evolving a collection replaces its entry, not by mutating one in place.
    """

    collection_name: str
    embedding_model: EmbeddingModel | MistralEmbeddingPreset
    document_type: type[Document] | None = None
    _field_mappings: list[FieldMapping] | None = None

    def __post_init__(self) -> None:
        _validate_identifier(self.collection_name)
        model = _resolve_embedding_model(self.embedding_model)
        object.__setattr__(self, "embedding_model", model)
        if self._field_mappings is None and self.document_type is not None:
            object.__setattr__(self, "_field_mappings", field_mappings(self.document_type))
        elif self._field_mappings is None:
            object.__setattr__(self, "_field_mappings", [])

    @classmethod
    def from_document_type(
        cls,
        collection_name: str,
        document_type: type[Document],
        embedding_model: EmbeddingModel | MistralEmbeddingPreset,
    ) -> "MistralSearchIndexCollectionSchema":
        """Build a schema from a Document subclass, for create/update operations."""
        return cls(
            collection_name=collection_name,
            document_type=document_type,
            embedding_model=embedding_model,
        )

    @classmethod
    def from_server(
        cls,
        name: str,
        embedding_model: EmbeddingModel,
        wire_schema: dict[str, Any],
    ) -> "MistralSearchIndexCollectionSchema":
        """Rebuild a schema from a server response, for the data plane (get_search_index)."""
        return cls(
            collection_name=name,
            embedding_model=embedding_model,
            _field_mappings=field_mappings_from_wire(wire_schema),
        )

    @property
    def index_name(self) -> str:
        return self.collection_name

    def custom_field_mappings(self) -> list[FieldMapping]:
        return list(self._field_mappings or [])

    def to_wire_schema(self) -> dict[str, Any]:
        document_fields: dict[str, dict[str, Any]] = {}
        chunk_fields: dict[str, dict[str, Any]] = {}
        for mapping in self.custom_field_mappings():
            definition: dict[str, Any] = {
                "type": mapping.wire_type,
                "indexed": mapping.indexed,
                "required": mapping.required,
            }
            if mapping.default is not None:
                definition["default"] = mapping.default
            if mapping.source == "document":
                document_fields[mapping.name] = definition
            else:
                chunk_fields[mapping.name] = definition
        return {"document_fields": document_fields, "chunk_fields": chunk_fields}

    def to_wire_config(self) -> dict[str, Any]:
        model: EmbeddingModel = cast(EmbeddingModel, self.embedding_model)
        embedding: dict[str, Any] = {
            "name": model.name,
            "dimensions": model.dimensions,
            "dtype": model.dtype.value,
            "distance_metric": model.distance_metric.value,
        }
        if isinstance(model, MistralEmbeddingModel):
            embedding["type"] = "mistral"
        else:
            embedding["type"] = "custom"
        return {"embedding": embedding}

    def validate_document(self, document: Document) -> None:
        """Check that every required custom field without a schema default is present.

        Fails fast before the network call with a clear message naming the missing field,
        rather than a generic server rejection after a round-trip.
        """
        for mapping in self.custom_field_mappings():
            if not mapping.required or mapping.default is not None:
                continue
            if mapping.source == "document":
                value = getattr(document, mapping.name, None)
                if value is None:
                    raise ValueError(f"Document {document.source_id!r} is missing required field {mapping.name!r}")
            else:
                for chunk in document.chunks:
                    value = getattr(chunk, mapping.name, None)
                    if value is None:
                        raise ValueError(
                            f"Chunk {chunk.id!r} of document {document.source_id!r} "
                            f"is missing required field {mapping.name!r}"
                        )
