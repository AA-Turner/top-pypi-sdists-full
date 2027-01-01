"""Serialization that preserves concrete model types across a round trip.

Offloading a document through a workflow and checkpointing one to storage need the same guarantee:
a document must come back as itself — its own class, the classes of its chunks and metadata, and
every field those add.

Two things make that non-trivial. ``Document`` and ``DocumentChunk`` are ``extra="forbid"``, so a
payload validated against a base class is *rejected* rather than trimmed; and ``chunks`` and both
``metadata`` fields are ``SerializeAsAny``, so their runtime type is not recoverable from the
annotation.

Concrete classes are therefore named per value rather than per field: one document routinely holds
chunks of several classes, and metadata of several more — an OCR page mixes plain,
confidence-scored and image-annotation chunk metadata. The names live in a map beside the payload,
keyed by path (``metadata``, ``chunks.3``, ``chunks.3.metadata``), never inside the payload itself:
metadata models are ``extra="allow"``, so any key reserved there could collide with a caller's own.

An entry is written only where the field's own annotation cannot recover the class. The common case
therefore records nothing, and an entry that fails to resolve is a genuine loss rather than
something to shrug at.

A path names fields and list positions, nothing else. A subtype held anywhere else — a dict value,
a set, a list of lists — has no path, so it is refused at serialization rather than written out and
silently downcast on the way back.
"""

import importlib
from collections.abc import Mapping
from typing import Any, cast, get_args

from pydantic import BaseModel, Field, ValidationError

from mistralai.search.toolkit.document.models import (
    Document,
)

# Stable identifiers for the types this package ships.
#
# The id on the left is a contract: it is written into checkpoints and workflow payloads that
# outlive the code producing them. The import path on the right is an implementation detail — move
# or rename a class and you update the path, and stored payloads keep resolving. Never reuse an id
# for a different type, and never repurpose one; retire it through `DocumentTypeRegistry.alias`.
_BUILTIN_TYPE_IDS: dict[str, str] = {
    # Documents
    "mistral.document.v1": "mistralai.search.toolkit.document.models:Document",
    "mistral.ocr-document.v1": "mistralai.search.toolkit.ingestion.extractors.mistral_ocr:OCRDocument",
    "mistral.pymupdf-document.v1": ("mistralai.search.toolkit.ingestion.extractors.pymupdf_extractor:PyMuPDFDocument"),
    "mistral.email-document.v1": "mistralai.search.toolkit.ingestion.extractors.email:EmailDocument",
    "mistral.audio-document.v1": (
        "mistralai.search.toolkit.ingestion.extractors.mistral_audio_transcription:AudioDocument"
    ),
    "mistral.html-document.v1": "mistralai.search.toolkit.ingestion.extractors.html:HTMLDocument",
    "mistral.plain-text-document.v1": ("mistralai.search.toolkit.ingestion.extractors.plain_text:PlainTextDocument"),
    "mistral.spreadsheet-document.v1": (
        "mistralai.search.toolkit.ingestion.extractors.spreadsheet:SpreadsheetDocument"
    ),
    "mistral.structured-spreadsheet-document.v1": (
        "mistralai.search.toolkit.ingestion.extractors.structured_spreadsheet:StructuredSpreadsheetDocument"
    ),
    "mistral.pptx-xml-document.v1": "mistralai.search.toolkit.ingestion.extractors.pptx_xml:PptxXmlDocument",
    # Chunks
    "mistral.document-chunk.v1": "mistralai.search.toolkit.document.models:DocumentChunk",
    "mistral.paged-document-chunk.v1": "mistralai.search.toolkit.document.models:PagedDocumentChunk",
    # Metadata
    "mistral.document-metadata.v1": "mistralai.search.toolkit.document.models:DocumentMetadata",
    "mistral.document-file-metadata.v1": "mistralai.search.toolkit.document.models:DocumentFileMetadata",
    "mistral.document-chunk-metadata.v1": "mistralai.search.toolkit.document.models:DocumentChunkMetadata",
    "mistral.paged-document-chunk-metadata.v1": ("mistralai.search.toolkit.document.models:PagedDocumentChunkMetadata"),
    "mistral.ocr-document-metadata.v1": (
        "mistralai.search.toolkit.ingestion.extractors.mistral_ocr:OCRDocumentMetadata"
    ),
    "mistral.pymupdf-document-metadata.v1": (
        "mistralai.search.toolkit.ingestion.extractors.pymupdf_extractor:PyMuPDFDocumentMetadata"
    ),
    "mistral.email-document-metadata.v1": ("mistralai.search.toolkit.ingestion.extractors.email:EmailDocumentMetadata"),
    "mistral.audio-document-metadata.v1": (
        "mistralai.search.toolkit.ingestion.extractors.mistral_audio_transcription:AudioDocumentMetadata"
    ),
    "mistral.html-document-metadata.v1": ("mistralai.search.toolkit.ingestion.extractors.html:HTMLDocumentMetadata"),
    "mistral.plain-text-document-metadata.v1": (
        "mistralai.search.toolkit.ingestion.extractors.plain_text:PlainTextDocumentMetadata"
    ),
    "mistral.spreadsheet-document-metadata.v1": (
        "mistralai.search.toolkit.ingestion.extractors.spreadsheet:SpreadsheetDocumentMetadata"
    ),
    "mistral.structured-spreadsheet-document-metadata.v1": (
        "mistralai.search.toolkit.ingestion.extractors.structured_spreadsheet:StructuredSpreadsheetDocumentMetadata"
    ),
    "mistral.structured-spreadsheet-chunk-metadata.v1": (
        "mistralai.search.toolkit.ingestion.extractors.structured_spreadsheet:StructuredSpreadsheetChunkMetadata"
    ),
    "mistral.pptx-xml-document-metadata.v1": (
        "mistralai.search.toolkit.ingestion.extractors.pptx_xml:PptxXmlDocumentMetadata"
    ),
    # Chunk metadata that is private to the module producing it. Private classes are the ones most
    # likely to be renamed, and they still reach durable payloads, so they need ids the most.
    "mistral.ocr-chunk-metadata.v1": "mistralai.search.toolkit.ingestion.extractors.mistral_ocr:_OcrChunkMetadata",
    "mistral.ocr-bounding-block-chunk-metadata.v1": (
        "mistralai.search.toolkit.ingestion.extractors.mistral_ocr:_BoundingBlockDocumentChunkMetadata"
    ),
    "mistral.image-annotation-chunk-metadata.v1": (
        "mistralai.search.toolkit.ingestion.extractors.mistral_ocr:_ImageAnnotationChunkMetadata"
    ),
    "mistral.pptx-xml-image-annotation-chunk-metadata.v1": (
        "mistralai.search.toolkit.ingestion.extractors.pptx_xml:_ImageAnnotationChunkMetadata"
    ),
    "mistral.summary-chunk-metadata.v1": (
        "mistralai.search.toolkit.ingestion.enrichment.summary:_SummaryChunkMetadata"
    ),
    "mistral.spreadsheet-summary-chunk-metadata.v1": (
        "mistralai.search.toolkit.ingestion.enrichment.spreadsheet_summary:SpreadsheetSummaryChunkMetadata"
    ),
}

_BUILTIN_IDS_BY_IMPORT_PATH: dict[str, str] = {path: type_id for type_id, path in _BUILTIN_TYPE_IDS.items()}

# Importing a class named by a payload can run import-time side effects, so the legacy
# import-path form is only followed inside this namespace.
_TOOLKIT_MODULE_PREFIX = "mistralai.search.toolkit."


class UnknownDocumentTypeError(LookupError):
    """Raised when a serialized type id cannot be resolved to a model class."""

    def __init__(self, type_id: str, reason: str | None = None) -> None:
        super().__init__(
            f"Unknown type id {type_id!r}{f' — {reason}' if reason else ''}. Types outside the "
            f"Search Toolkit namespace must be registered with "
            f"`DocumentTypeRegistry.register(<id>, <class>)` before deserializing."
        )
        self.type_id = type_id
        self.reason = reason


class UnregisteredDocumentTypeError(LookupError):
    """Raised when a class has no id that could be read back, so no payload should name it."""

    def __init__(self, model_type: type[BaseModel]) -> None:
        super().__init__(
            f"{_import_path(model_type)} has no stable type id, so a payload naming it could not be "
            f"read back after the class moves. Register a class of your own with "
            f"`DocumentTypeRegistry.register(<id>, <class>)`; a class shipped by the Search Toolkit "
            f"is missing an entry in `_BUILTIN_TYPE_IDS`."
        )
        self.model_type = model_type


class DocumentTypeConflictError(ValueError):
    """Raised when a registration cannot stand: it would rebind an id, give one class a second id,
    or claim an id that is not the caller's to claim."""


class MalformedSerializedDocumentError(ValueError):
    """Raised when an envelope's recorded types do not line up with its payload."""


class UnaddressableValueError(ValueError):
    """Raised when a document holds a subtype somewhere no recorded path could name it."""

    def __init__(self, path: str, held: type[BaseModel], declared: type[BaseModel] | None) -> None:
        expected = declared.__name__ if declared is not None else "no model"
        super().__init__(
            f"{path!r} holds a {held.__name__} where the annotation declares {expected}, inside a "
            f"container that recorded paths cannot address — they name fields and list positions "
            f"only. Its class could not be recorded, so it would come back as {expected}. Hold it "
            f"in a field of its own, in a list, or in a model that wraps the container."
        )
        self.path = path
        self.held = held


def _declared_model(annotation: Any) -> type[BaseModel] | None:
    """The model class an annotation declares, seen through wrappers and containers.

    ``Sequence[SerializeAsAny[DocumentChunk]]`` declares ``DocumentChunk``; a subclass that narrows
    the field to ``Sequence[ContractChunk]`` declares ``ContractChunk``.
    """
    if isinstance(annotation, type) and issubclass(annotation, BaseModel):
        return annotation
    for arg in get_args(annotation):
        found = _declared_model(arg)
        if found is not None:
            return found
    return None


def _declared_field_model(owner: type[BaseModel], field_name: str) -> type[BaseModel] | None:
    field = owner.model_fields.get(field_name)
    return None if field is None else _declared_model(field.annotation)


def _reject_blank_id(type_id: str) -> None:
    """A blank id is already spoken for: ``ExtractionCheckpoint`` writes an empty ``document_type``
    for a checkpoint predating stable ids, and reads it back as a plain base document. A class
    registered under one would be restored as ``Document``, losing exactly what the id was for."""
    if not type_id.strip():
        raise DocumentTypeConflictError(
            "A type id must not be blank; the empty id marks a checkpoint written before ids existed"
        )


def _import_path(model_type: type[BaseModel]) -> str:
    return f"{model_type.__module__}:{model_type.__qualname__}"


class _NotImportable(Exception):
    """Why an import-path id could not be turned into a model class."""


def _import_from_toolkit(import_path: str) -> type[BaseModel]:
    """Import the class an import-path id names, or say what stopped it.

    Every refusal carries its reason, and an import that failed on its own keeps that error as the
    cause. Otherwise a typo, a genuinely broken extractor module and a name that points at a
    function all surface as the same bare "unknown type id".
    """
    module_name, _, qualname = import_path.partition(":")
    if not module_name.startswith(_TOOLKIT_MODULE_PREFIX):
        raise _NotImportable(f"{module_name!r} is outside the Search Toolkit namespace")
    if not qualname:
        raise _NotImportable("nothing follows the ':' to name a class")

    try:
        resolved: Any = importlib.import_module(module_name)
    except ImportError as error:
        raise _NotImportable(f"{module_name!r} could not be imported: {error}") from error

    try:
        for part in qualname.split("."):
            resolved = getattr(resolved, part)
    except AttributeError as error:
        raise _NotImportable(f"{module_name!r} has no {qualname!r}") from error

    if not isinstance(resolved, type):
        raise _NotImportable(f"{qualname!r} is a {type(resolved).__name__}, not a class")
    if not issubclass(resolved, BaseModel):
        raise _NotImportable(f"{qualname!r} is not a pydantic model")
    return resolved


def _is_importable(import_path: str) -> bool:
    """Whether an import path names a class, for the guards that only need a yes or no."""
    try:
        _import_from_toolkit(import_path)
    except _NotImportable:
        return False
    return True


class DocumentTypeRegistry:
    """Maps type ids to the concrete classes used in document transport: documents, chunks, and
    their metadata.

    The types this package ships resolve out of the box, by stable id or by import path. A class
    of your own has to be registered: an id is only worth writing if it can be read back, and
    nothing outside this namespace is importable from a payload.

    Resolution never eagerly imports: the id-to-class mapping is a table of strings, and the import
    happens on first use. Pre-registering the shipped types would mean importing every extractor
    module, which is both heavy and a cycle, since extractors import this package.
    """

    def __init__(self) -> None:
        self._registered: dict[str, type[BaseModel]] = {}
        self._ids_by_import_path: dict[str, str] = {}
        self._aliases: dict[str, str] = {}
        # Resolved shipped types, kept apart from the registrations so that memoizing a lookup
        # never looks like a binding a later `register` would have to conflict with.
        self._resolved: dict[str, type[BaseModel]] = {}

    def register(self, type_id: str, model_type: type[BaseModel]) -> None:
        """Bind a stable id to a class, so payloads stay readable across a rename or a module move.

        Rebinding is refused rather than applied. An id is a contract: silently pointing an
        existing one at another class would restore stored documents as the wrong type, and
        silently giving a class a second id would make ``id_for`` depend on registration order.
        Re-registering the same pair is a no-op, so idempotent setup code stays fine.
        """
        _reject_blank_id(type_id)
        import_path = _import_path(model_type)

        claimed = (
            _BUILTIN_TYPE_IDS.get(type_id)
            or (_import_path(self._registered[type_id]) if type_id in self._registered else None)
            or (type_id if _is_importable(type_id) else None)
        )
        if claimed is not None and claimed != import_path:
            raise DocumentTypeConflictError(f"Type id {type_id!r} is already bound to {claimed}, not to {import_path}")

        held = self._ids_by_import_path.get(import_path) or _BUILTIN_IDS_BY_IMPORT_PATH.get(import_path)
        if held is not None and held != type_id:
            raise DocumentTypeConflictError(f"{import_path} already has the type id {held!r}; use `alias` to retire it")

        aliased = self._aliases.get(type_id)
        if aliased is not None:
            raise DocumentTypeConflictError(
                f"Type id {type_id!r} is an alias for {aliased!r}; aliases win at resolution, so this "
                f"registration would never be reached"
            )

        self._registered[type_id] = model_type
        self._registered[import_path] = model_type
        self._ids_by_import_path[import_path] = type_id

    def _names_a_class(self, type_id: str) -> bool:
        """Whether ``type_id`` already resolves on its own, ignoring aliases."""
        if type_id in _BUILTIN_TYPE_IDS or type_id in self._registered:
            return True
        return _is_importable(type_id)

    def _alias_chain(self, type_id: str) -> list[str]:
        """``type_id`` and every id it forwards to, ending at one that is not itself an alias."""
        chain = [type_id]
        seen = {type_id}
        while (target := self._aliases.get(chain[-1])) is not None:
            if target in seen:
                raise DocumentTypeConflictError(f"Alias cycle: {' -> '.join([*chain, target])}")
            chain.append(target)
            seen.add(target)
        return chain

    def alias(self, retired_type_id: str, type_id: str) -> None:
        """Keep a retired id resolvable after the type it named was given a new one.

        Only a retired id may be aliased. Aliases are consulted before anything else, so allowing
        one over a live id would redirect it past every check ``register`` makes — the shipped ids
        included — and quietly restore stored documents as another class.

        Aliases chain, because renames do: a class renamed twice leaves ``v1 -> v2 -> v3``, with
        ``v2`` retired by the second rename exactly as ``v1`` was by the first. Only a cycle is
        refused, and at the call that would close it.
        """
        _reject_blank_id(retired_type_id)
        _reject_blank_id(type_id)

        if self._names_a_class(retired_type_id):
            raise DocumentTypeConflictError(
                f"Type id {retired_type_id!r} still names a class; only a retired id can be aliased"
            )

        existing = self._aliases.get(retired_type_id)
        if existing is not None and existing != type_id:
            raise DocumentTypeConflictError(
                f"Type id {retired_type_id!r} is already aliased to {existing!r}, not to {type_id!r}"
            )

        if retired_type_id in self._alias_chain(type_id):
            raise DocumentTypeConflictError(
                f"Aliasing {retired_type_id!r} to {type_id!r} would close a cycle: "
                f"{' -> '.join(self._alias_chain(type_id))} -> {retired_type_id}"
            )

        self._aliases[retired_type_id] = type_id

    def id_for(self, model_type: type[BaseModel]) -> str:
        """The id to write for ``model_type``.

        Only a stable id is ever written: one this registry holds, or one this package ships. The
        import-path form ``resolve`` also accepts is for reading payloads written before stable ids
        existed — minting a new one would produce a payload whose readability depends on the class
        never moving, which is the failure stable ids exist to prevent.
        """
        import_path = _import_path(model_type)
        registered = self._ids_by_import_path.get(import_path)
        if registered is not None:
            return registered

        builtin = _BUILTIN_IDS_BY_IMPORT_PATH.get(import_path)
        if builtin is not None:
            return builtin

        raise UnregisteredDocumentTypeError(model_type)

    def resolve(self, type_id: str) -> type[BaseModel]:
        resolved_id = self._alias_chain(type_id)[-1]

        known = self._registered.get(resolved_id) or self._resolved.get(resolved_id)
        if known is not None:
            return known

        import_path = _BUILTIN_TYPE_IDS.get(resolved_id, resolved_id)
        try:
            imported = _import_from_toolkit(import_path)
        except _NotImportable as error:
            raise UnknownDocumentTypeError(type_id, str(error)) from error

        self._resolved[resolved_id] = imported
        return imported


class SerializedDocument(BaseModel):
    """A document reduced to type ids and an inert payload.

    ``payload`` is a raw mapping, deliberately not annotated ``Document`` or
    ``SerializeAsAny[Document]``. Either annotation makes Pydantic validate it against the base
    class on the way in, and ``Document`` is ``extra="forbid"``, so a subclass field is rejected
    before any type id can be read.

    ``nested_type_ids`` names the concrete class of each value the annotations cannot recover,
    keyed by its path within the payload: ``metadata``, ``chunks.<i>``, ``chunks.<i>.metadata``.
    Indexing by element rather than by field is what lets one ``chunks`` list hold several classes.
    It stays out of ``payload`` so that nothing has to be reserved inside models that accept extra
    keys, and it is empty for a document whose annotations already describe it.
    """

    type_id: str
    payload: dict[str, Any]
    nested_type_ids: dict[str, str] = Field(default_factory=dict)


def _record_types(
    value: BaseModel,
    prefix: str,
    nested: dict[str, str],
    registry: DocumentTypeRegistry,
) -> None:
    """Record the class of every model-valued field under ``value`` the annotations cannot recover.

    Driven by the values rather than the annotations, so a shape this cannot address is recognised
    from what it actually holds rather than from how it was declared.
    """
    for name in type(value).model_fields:
        held = getattr(value, name, None)
        declared = _declared_field_model(type(value), name)
        path = f"{prefix}{name}"
        if isinstance(held, BaseModel):
            _record_one(held, declared, path, nested, registry)
        elif isinstance(held, (list, tuple)):
            for index, item in enumerate(held):
                item_path = f"{path}.{index}"
                if isinstance(item, BaseModel):
                    _record_one(item, declared, item_path, nested, registry)
                else:
                    _reject_unaddressable(item, declared, item_path)
        else:
            _reject_unaddressable(held, declared, path)


def _reject_unaddressable(value: Any, declared: type[BaseModel] | None, path: str) -> None:
    """Refuse a subtype held where no path could name it — a dict value, a set, a nested list.

    Only an actual subtype is refused. A container whose contents match their annotation loses
    nothing by going unrecorded, so those keep working; it is the polymorphism that has nowhere to
    be written down. Refusing beats the alternative of returning it downcast, and beats extending
    paths to dict keys, which a key containing a dot would make ambiguous.

    Matching its annotation does not end the search. A model of exactly the declared class can hold
    a polymorphic field of its own, and that field is no more addressable than its container, so
    the walk carries on through it with each level checked against its own annotation. Everything
    below an unaddressable container is unaddressable too, which the ``[]`` in the trail marks.
    """
    if isinstance(value, BaseModel):
        if type(value) is not declared:
            raise UnaddressableValueError(path, type(value), declared)
        for name in type(value).model_fields:
            held = getattr(value, name, None)
            _reject_unaddressable(held, _declared_field_model(type(value), name), f"{path}.{name}")
    elif isinstance(value, Mapping):
        for item in value.values():
            _reject_unaddressable(item, declared, f"{path}[]")
    elif isinstance(value, (list, tuple, set, frozenset)):
        for item in value:
            _reject_unaddressable(item, declared, f"{path}[]")


def _record_one(
    held: BaseModel,
    declared: type[BaseModel] | None,
    path: str,
    nested: dict[str, str],
    registry: DocumentTypeRegistry,
) -> None:
    if type(held) is not declared:
        nested[path] = registry.id_for(type(held))
    _record_types(held, f"{path}.", nested, registry)


def serialize_document(document: Document, registry: DocumentTypeRegistry) -> SerializedDocument:
    """Reduce a document to a form that survives JSON without losing any concrete type."""
    # Dumped first: a payload pydantic cannot render is its problem to report, and the walk below
    # assumes the object graph is finite.
    payload = document.model_dump(mode="json")

    nested: dict[str, str] = {}
    _record_types(document, "", nested, registry)

    return SerializedDocument(
        type_id=registry.id_for(type(document)),
        payload=payload,
        nested_type_ids=nested,
    )


def _resolve_document_type(registry: DocumentTypeRegistry, type_id: str) -> type[Document]:
    return cast("type[Document]", _resolved_as(registry, type_id, Document, at="<document>"))


def _resolved_as(
    registry: DocumentTypeRegistry, type_id: str, category: type[BaseModel], *, at: str
) -> type[BaseModel]:
    """Resolve ``type_id``, insisting it names a class that can fill ``at``.

    Nothing stops a payload from naming a chunk metadata class for a document's metadata. The two
    share no base, so left unchecked the mismatch surfaces later as a plain validation error on the
    document — which the checkpoint fallback absorbs, answering with a downcast document.
    """
    resolved = registry.resolve(type_id)
    if not issubclass(resolved, category):
        raise MalformedSerializedDocumentError(
            f"Recorded type {type_id!r} at {at!r} names {_import_path(resolved)}, not a {category.__name__}"
        )
    return resolved


def _validated(model_type: type[BaseModel], raw: Any, *, at: str) -> BaseModel:
    """Validate a nested value, reporting a failure as this envelope's rather than the model's.

    The distinction is what stops a caller from absorbing it. ``ExtractionCheckpoint`` falls back
    to the base ``Document`` on a ``ValidationError``, which is right when the document's own class
    has drifted — but a nested failure has no such fallback: the base class accepts almost any
    metadata, so it would answer with a downcast document and call it a cache hit.
    """
    try:
        return model_type.model_validate(raw)
    except ValidationError as error:
        raise MalformedSerializedDocumentError(
            f"Payload at {at!r} does not fit its recorded type {_import_path(model_type)}: {error}"
        ) from error


def _restore_fields(
    payload: dict[str, Any],
    model_type: type[BaseModel],
    prefix: str,
    nested: dict[str, str],
    registry: DocumentTypeRegistry,
    consumed: set[str],
) -> dict[str, Any]:
    """Rebuild every model-valued field of ``payload``, mirroring the walk that recorded them."""
    restored = dict(payload)
    for name in model_type.model_fields:
        declared = _declared_field_model(model_type, name)
        if declared is None or name not in restored:
            continue
        held = restored[name]
        path = f"{prefix}{name}"
        if isinstance(held, list):
            restored[name] = [
                _restore_value(item, declared, f"{path}.{index}", nested, registry, consumed)
                for index, item in enumerate(held)
            ]
        else:
            restored[name] = _restore_value(held, declared, path, nested, registry, consumed)
    return restored


def _restore_value(
    raw: Any,
    declared: type[BaseModel],
    path: str,
    nested: dict[str, str],
    registry: DocumentTypeRegistry,
    consumed: set[str],
) -> Any:
    """Rebuild the value at ``path``, and everything under it.

    Without a recorded id the raw mapping is handed back for the parent's own validation to type,
    which is right whenever the annotation already names the class. With one, the value is built
    here so that the fields a subclass added survive the parent's `extra="forbid"`.
    """
    recorded = nested.get(path)
    if recorded is not None:
        consumed.add(path)
    model_type = _resolved_as(registry, recorded, declared, at=path) if recorded is not None else declared
    if not isinstance(raw, Mapping):
        return raw  # not ours to interpret; the parent's validation reports it
    inner = _restore_fields(dict(raw), model_type, f"{path}.", nested, registry, consumed)
    return _validated(model_type, inner, at=path) if recorded is not None else inner


def deserialize_document(serialized: SerializedDocument, registry: DocumentTypeRegistry) -> Document:
    """Rebuild a document, and everything inside it, as their concrete classes."""
    document_type = _resolve_document_type(registry, serialized.type_id)
    nested = serialized.nested_type_ids
    consumed: set[str] = set()

    restored = _restore_fields(dict(serialized.payload), document_type, "", nested, registry, consumed)

    # Every recorded type must have been applied. One that was not means the payload and the map
    # disagree — the payload was truncated, or the two were written apart — and restoring the part
    # that happens to line up would pass that off as whole.
    orphans = sorted(set(nested) - consumed)
    if orphans:
        raise MalformedSerializedDocumentError(f"Recorded types {orphans} address values the payload does not contain")

    # Nested values go in as built instances where one was recorded: validating them in place would
    # use the declared annotation, which for a base Document is the base chunk class, and that
    # rejects whatever a subclass added. Instances pass an isinstance check untouched, so the
    # document is still validated as a whole — its own validators run, and a `tuple[...]` field
    # stays a tuple.
    return document_type.model_validate(restored)


__all__ = [
    "DocumentTypeConflictError",
    "DocumentTypeRegistry",
    "MalformedSerializedDocumentError",
    "SerializedDocument",
    "UnaddressableValueError",
    "UnknownDocumentTypeError",
    "UnregisteredDocumentTypeError",
    "deserialize_document",
    "serialize_document",
]
