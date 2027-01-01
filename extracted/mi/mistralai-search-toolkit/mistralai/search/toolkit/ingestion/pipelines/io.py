from pathlib import Path

from structlog import get_logger

from mistralai.search.toolkit.common.io import create_safe_filename
from mistralai.search.toolkit.document import Document
from mistralai.search.toolkit.document.serialization import DocumentTypeRegistry
from mistralai.search.toolkit.ingestion.pipelines.models import ExtractionCheckpoint
from mistralai.search.toolkit.storage import FilesystemStorage, ObjectNotFoundError, ObjectStorage

logger = get_logger(__name__)

_DEFAULT_DOCUMENT_TYPES = DocumentTypeRegistry()


def _safe_key(key: str) -> str:
    return key.replace("/", "_").replace("\\", "_").replace(":", "_")


def _checkpoint_object_key(key: str) -> str:
    """Object key for a document's extraction checkpoint."""
    return f"extraction_{_safe_key(key)}.jsonl"


async def save_extraction_checkpoint(
    storage: ObjectStorage | None,
    key: str,
    document: Document,
    extractor_type: str,
    extractor_config: dict | None = None,
    document_types: DocumentTypeRegistry | None = None,
) -> None:
    """Persist extraction results for ``key`` through ``storage`` (no-op when storage is None).

    Failures are logged and swallowed: a checkpoint-write problem must never fail ingestion.

    Pass ``document_types`` when the document, its chunks or their metadata use classes of your
    own: those have to be registered before they can be named. Without it such a document is not
    checkpointed at all — writing an id nothing could resolve would only defer the failure to the
    next run — so the write is skipped and logged, and the next load is an ordinary miss. Documents
    built entirely from Search Toolkit types need no registry.
    """
    if storage is None:
        return

    object_key = _checkpoint_object_key(key)
    try:
        checkpoint = ExtractionCheckpoint.for_document(
            document_path=key,
            document_id=document.id,
            document=document,
            extractor_type=extractor_type,
            registry=document_types or _DEFAULT_DOCUMENT_TYPES,
            extractor_config=extractor_config or {},
        )
        await storage.put(object_key, checkpoint.model_dump_json().encode("utf-8"), overwrite=True)
        logger.info("Saved extraction checkpoint", checkpoint_key=object_key)
    except Exception as e:  # noqa: BLE001 - caching must never break ingestion
        logger.error("Failed to save extraction checkpoint", checkpoint_key=object_key, error=str(e))


async def load_extraction_checkpoint(
    storage: ObjectStorage | None,
    key: str,
    *,
    extractor_type: str | None = None,
    document_types: DocumentTypeRegistry | None = None,
) -> Document | None:
    """Load a cached extraction ``Document`` for ``key``, or None on miss/mismatch/error.

    When ``extractor_type`` is provided, a checkpoint written by a different extractor is treated as
    stale and ignored, so a changed pipeline re-extracts. Callers that need finer invalidation
    (extractor config, model, ...) should encode it into ``key``.

    Pass the same ``document_types`` used to write the checkpoint. A recorded class the registry
    cannot resolve is reported as a miss rather than stood in for, so the pipeline re-extracts
    instead of returning a document downcast to its base type. Toolkit types resolve without it.
    """
    if storage is None:
        return None

    object_key = _checkpoint_object_key(key)
    try:
        raw = await storage.get(object_key)
    except ObjectNotFoundError:
        return None
    except Exception as e:  # noqa: BLE001 - a cache read must never break ingestion
        logger.warning("Failed to read extraction checkpoint", checkpoint_key=object_key, error=str(e))
        return None

    try:
        checkpoint = ExtractionCheckpoint.model_validate_json(raw)
    except Exception as e:  # noqa: BLE001
        logger.warning("Failed to parse extraction checkpoint", checkpoint_key=object_key, error=str(e))
        return None

    if extractor_type is not None and checkpoint.extractor_type != extractor_type:
        return None

    try:
        document = checkpoint.restored_document(document_types or _DEFAULT_DOCUMENT_TYPES)
    except Exception as e:  # noqa: BLE001 - an unrestorable checkpoint is a miss, not a failure
        logger.warning("Failed to restore extraction checkpoint", checkpoint_key=object_key, error=str(e))
        return None

    logger.info("Loaded extraction checkpoint", checkpoint_key=object_key)
    return document


async def delete_extraction_checkpoint(storage: ObjectStorage | None, key: str) -> None:
    """Delete the extraction checkpoint for ``key`` (best-effort; no-op when storage is None).

    Missing objects and any storage error are logged and swallowed: cleanup must never fail a
    successful ingestion nor mask an ingestion failure.
    """
    if storage is None:
        return
    object_key = _checkpoint_object_key(key)
    try:
        await storage.delete(object_key)
        logger.info("Deleted extraction checkpoint", checkpoint_key=object_key)
    except ObjectNotFoundError:
        return
    except Exception as e:  # noqa: BLE001 - cleanup must never break ingestion
        logger.warning("Failed to delete extraction checkpoint", checkpoint_key=object_key, error=str(e))


# --- Backwards-compatible filesystem shims (checkpoint_dir on Pipeline) -------------------------


async def save_jsonl_checkpoint(
    checkpoint_dir: Path | None,
    doc_path: Path,
    document: Document,
    extractor_type: str,
    extractor_config: dict | None = None,
) -> None:
    """Filesystem-backed checkpoint save (delegates to the ObjectStorage path)."""
    if not checkpoint_dir:
        return
    await save_extraction_checkpoint(
        FilesystemStorage(checkpoint_dir),
        create_safe_filename(doc_path),
        document,
        extractor_type,
        extractor_config,
    )


async def load_jsonl_checkpoint(
    checkpoint_dir: Path | None,
    doc_path: Path,
    *,
    extractor_type: str | None = None,
) -> Document | None:
    """Filesystem-backed checkpoint load (delegates to the ObjectStorage path)."""
    if not checkpoint_dir:
        return None
    return await load_extraction_checkpoint(
        FilesystemStorage(checkpoint_dir),
        create_safe_filename(doc_path),
        extractor_type=extractor_type,
    )
