"""The ``ocr_document`` tool: extract the text of an image or PDF in the Session's sandbox with Mistral OCR.

It reads the document through ``ctx.sandbox``, sends it to the OCR API as a data URL, and writes the transcript, one
Markdown file per page, the extracted images and a manifest into the sandbox, read-only. The model gets the paths and a
bounded preview: the document and image bytes never leave the activity that runs the tool, so they never reach a
Temporal payload.

The artifacts are keyed on the SHA-256 of the document, so OCR-ing the same bytes again reuses them instead of paying
for a second OCR call. A sandbox driver writes files from the SDK under its own folder, outside the workspace, so they
stay out of the repository. Checkpoints keep them with the other managed files, and a replaced sandbox that lost them
OCRs the document again. ``file_analysis`` defines the tool, ``experimental.pattern.tool.ocr_document``, marked to
reach the sandbox, next to ``analyze_image``, which sends PDFs to this tool.
"""

import base64
import binascii
import hashlib
import json
import posixpath
from dataclasses import dataclass
from typing import Literal, Self
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, JsonValue, model_validator

from mistralai.client import models as mistralai_models
from mistralai.client.errors import MistralError
from mistralai.vibe.harness.runtime.sandbox import (
    FileSource,
    ResolvedFile,
    ResolvedFiles,
    SandboxWriteFilesRequest,
    register_file_resolver,
)
from mistralai.vibe.harness.runtime.sandbox_loss import is_sandbox_lost_error
from mistralai.vibe_agents._internal.mistral_clients import MistralClientFactory
from mistralai.vibe_agents.sdk.authoring.contracts import ToolCallbackContext, bound_sandbox_port
from mistralai.vibe_agents.sdk.authoring.tool_errors import ToolError
from mistralai.vibe_agents.sdk.resources._sandbox_files import (
    MediaType,
    normalize_path,
    read_bounded,
    require_workspace,
    sniff_media_type,
    truncate_utf8,
)
from mistralai.vibe_agents.sdk.resources.analyze_image import workflow_mistral_client

OCR_DOCUMENT_TOOL_NAME = "ocr_document"
OCR_DOCUMENT_DESCRIPTION = (
    "Extract text from a sandbox-readable image or PDF. Always saves the full transcript, per-page Markdown, "
    "and extracted images in a read-only sandbox folder whose paths the result lists. For an upload:// link, "
    "call materialize_resource first and pass the path it returns. Use read_file for ordinary text files."
)
# The OCR model ``experimental.pattern.tool.ocr_document`` calls (Mistral OCR 4.1), pinned as
# ``ANALYZE_IMAGE_MODEL`` is.
OCR_DOCUMENT_MODEL = "mistral-ocr-4-1"

# The sandbox folder the artifacts of one document go under, ``<namespace>/<sha256>``; drivers relocate it.
_ARTIFACT_NAMESPACE = "/tool-results/ocr"
_ARTIFACT_RESOLVER = "agents-sdk-ocr-artifacts"
_SECTION_SEPARATOR = "\n\n"
# Where a driver put a root's artifacts when it did not announce it, so the next call in this process finds them.
_written_roots: dict[str, str] = {}


class DocumentOCRSettings(BaseModel):
    """Limits of ``ocr_document``.

    The model is the caller's: ``experimental.pattern.tool.ocr_document`` calls ``OCR_DOCUMENT_MODEL``.
    """

    model_config = ConfigDict(frozen=True)

    timeout_seconds: float = Field(default=120.0, gt=0.0)
    max_document_bytes: int = Field(default=50_000_000, gt=0)
    max_artifact_bytes: int = Field(default=100_000_000, gt=0)
    max_output_bytes: int = Field(default=64_000, gt=0)
    preview_bytes: int = Field(default=8_000, gt=0)
    max_manifest_bytes: int = Field(default=2_000_000, gt=0)
    max_pages: int = Field(default=1_000, gt=0)
    max_images: int = Field(default=5_000, gt=0)

    @model_validator(mode="after")
    def _validate_preview_bytes(self) -> Self:
        if self.preview_bytes > self.max_output_bytes:
            raise ValueError("preview_bytes must be less than or equal to max_output_bytes")
        return self


class OCRDocumentArgs(BaseModel):
    model_config = ConfigDict(extra="ignore")

    path: str = Field(
        min_length=1,
        description="Image or PDF path readable in the sandbox. Relative paths resolve from the workspace.",
    )


class OCRArtifactImage(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    status: Literal["available", "unavailable"]
    path: str | None = None

    @model_validator(mode="after")
    def _validate_status_path(self) -> Self:
        if self.status == "available" and self.path is None:
            raise ValueError("Available OCR artifact images require a path")
        if self.status == "unavailable" and self.path is not None:
            raise ValueError("Unavailable OCR artifact images cannot have a path")
        return self


class OCRArtifactPage(BaseModel):
    model_config = ConfigDict(extra="forbid")

    index: int
    path: str
    images: list[OCRArtifactImage]


class OCRArtifactManifest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schema_version: Literal[1] = 1
    source_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    media_type: MediaType
    model: str
    transcript_path: str
    transcript_bytes: int = Field(ge=0)
    transcript_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    transcript_preview: str
    pages: list[OCRArtifactPage]


@dataclass(frozen=True, slots=True)
class OCRArtifactPlan:
    """The files of one document's artifacts, with paths relative to ``root``."""

    root: str
    manifest: OCRArtifactManifest
    files: list[ResolvedFile]


class _ArtifactResolver:
    """Hand the sandbox driver the artifacts the tool is writing, from this process.

    The tool runs in the activity that writes them, so only a key enters the write request, never the bytes.
    """

    def __init__(self) -> None:
        self.pending: dict[str, tuple[ResolvedFile, ...]] = {}

    async def __call__(self, refs: JsonValue) -> ResolvedFiles:
        if not isinstance(refs, str) or (files := self.pending.get(refs)) is None:
            raise RuntimeError("the OCR artifacts being written are not known to this process")
        return ResolvedFiles(files=files)


_artifact_resolver = _ArtifactResolver()


async def run_ocr_document(
    ctx: ToolCallbackContext,
    args: OCRDocumentArgs,
    *,
    model: str,
    settings: DocumentOCRSettings | None = None,
    client_factory: MistralClientFactory | None = None,
) -> str:
    """OCR the document with ``model``, or reuse its artifacts; return their paths and a bounded preview.

    Every failure the model can act on raises ``ToolError`` with a message it reads as written. A lost
    sandbox leaves as raised, so the Session replaces it.
    """

    settings = settings or DocumentOCRSettings()
    workspace = require_workspace(ctx, tool=OCR_DOCUMENT_TOOL_NAME)
    source_path = normalize_path(args.path, workspace, tool=OCR_DOCUMENT_TOOL_NAME)
    content = await read_bounded(
        ctx,
        source_path,
        settings.max_document_bytes,
        tool=OCR_DOCUMENT_TOOL_NAME,
        too_large=f"Documents larger than {settings.max_document_bytes} bytes cannot be processed.",
    )
    media_type = sniff_media_type(content)
    if media_type is None:
        raise ToolError("ocr_document supports only PDF, PNG, JPEG, GIF, and WebP files.")
    source_sha256 = hashlib.sha256(content).hexdigest()
    root = posixpath.join(_ARTIFACT_NAMESPACE, source_sha256)
    artifact_root = _resolve_artifact_root(ctx, root)
    cached = await _read_cached_manifest(ctx, artifact_root, source_sha256, settings)
    if cached is not None:
        return format_tool_result(source_path, artifact_root, cached, settings)

    response = await _process(content, media_type, model, settings, client_factory or workflow_mistral_client)
    plan = prepare_artifacts(
        artifact_root=artifact_root,
        media_type=media_type,
        response=response,
        source_sha256=source_sha256,
        settings=settings,
    )
    written_root = await _write_artifacts(ctx, root, plan.files)
    if written_root != artifact_root:
        # The driver put the files elsewhere than it announced: rewrite them with paths that name where they are.
        plan = prepare_artifacts(
            artifact_root=written_root,
            media_type=media_type,
            response=response,
            source_sha256=source_sha256,
            settings=settings,
        )
        written_root = await _write_artifacts(ctx, root, plan.files)
        _written_roots[root] = written_root
    return format_tool_result(source_path, written_root, plan.manifest, settings)


def prepare_artifacts(
    *,
    artifact_root: str,
    media_type: MediaType,
    response: mistralai_models.OCRResponse,
    source_sha256: str,
    settings: DocumentOCRSettings,
) -> OCRArtifactPlan:
    if not response.pages:
        raise ToolError("OCR returned no pages.")
    if len(response.pages) > settings.max_pages:
        raise ToolError(f"OCR returned more than max_pages={settings.max_pages}.")
    image_count = sum(len(page.images) for page in response.pages)
    if image_count > settings.max_images:
        raise ToolError(f"OCR returned more than max_images={settings.max_images}.")
    page_files: list[ResolvedFile] = []
    image_files: list[ResolvedFile] = []
    artifact_pages: list[OCRArtifactPage] = []
    page_contents: list[str] = []
    artifact_bytes = 0
    max_artifact_bytes = settings.max_artifact_bytes

    for page_number, page in enumerate(sorted(response.pages, key=lambda item: item.index), start=1):
        page_label = f"{page_number:04d}"
        artifact_images: list[OCRArtifactImage] = []
        replacements: dict[str, str] = {}
        for image_number, image in enumerate(page.images, start=1):
            encoded_image = image.image_base64
            if not isinstance(encoded_image, str) or not encoded_image:
                artifact_images.append(OCRArtifactImage(id=image.id, status="unavailable"))
                replacements[image.id] = f"[Extracted image unavailable: {image.id}]"
                continue

            image_bytes = decode_extracted_image(
                encoded_image,
                page_number,
                image_number,
                max_bytes=max_artifact_bytes - artifact_bytes,
            )
            relative_path = f"images/page-{page_label}-image-{image_number:04d}.{image_extension(image_bytes)}"
            image_path = posixpath.join(artifact_root, relative_path)
            artifact_images.append(OCRArtifactImage(id=image.id, status="available", path=image_path))
            replacements[image.id] = f"[Extracted image: {image_path}]"
            artifact_bytes = _append_artifact_file(
                image_files, relative_path, image_bytes, artifact_bytes, max_artifact_bytes
            )

        page_content = format_page_markdown(page.markdown, page_number, replacements)
        relative_page_path = f"pages/page-{page_label}.md"
        page_contents.append(page_content)
        artifact_bytes = _append_artifact_file(
            page_files, relative_page_path, page_content.encode(), artifact_bytes, max_artifact_bytes
        )
        artifact_pages.append(
            OCRArtifactPage(
                index=page.index, path=posixpath.join(artifact_root, relative_page_path), images=artifact_images
            )
        )

    transcript = "\n\n".join(page_contents)
    transcript_bytes = transcript.encode()
    manifest = OCRArtifactManifest(
        source_sha256=source_sha256,
        media_type=media_type,
        model=response.model,
        transcript_path=posixpath.join(artifact_root, "transcript.md"),
        transcript_bytes=len(transcript_bytes),
        transcript_sha256=hashlib.sha256(transcript_bytes).hexdigest(),
        transcript_preview=truncate_utf8(transcript, settings.max_output_bytes),
        pages=artifact_pages,
    )
    manifest_content = json.dumps(
        manifest.model_dump(mode="json"),
        ensure_ascii=False,
        indent=2,
        sort_keys=True,
    ).encode("utf-8")
    # A later call reads the manifest with this limit: a larger one could never be reused.
    if len(manifest_content) > settings.max_manifest_bytes:
        raise ToolError(f"OCR manifest exceeds max_manifest_bytes={settings.max_manifest_bytes}.")
    artifact_files = [*page_files, *image_files]
    artifact_bytes = _append_artifact_file(
        artifact_files, "transcript.md", transcript_bytes, artifact_bytes, max_artifact_bytes
    )
    _append_artifact_file(artifact_files, "manifest.json", manifest_content, artifact_bytes, max_artifact_bytes)
    return OCRArtifactPlan(root=artifact_root, manifest=manifest, files=artifact_files)


def format_page_markdown(markdown: str, page_number: int, replacements: dict[str, str]) -> str:
    content = markdown
    for image_id, replacement in replacements.items():
        content = content.replace(f"![{image_id}]({image_id})", replacement)
    return f"--- Page {page_number} ---\n\n{content}"


def decode_extracted_image(encoded_image: str, page_number: int, image_number: int, *, max_bytes: int) -> bytes:
    encoded = encoded_image
    if encoded_image.startswith("data:"):
        header, separator, encoded = encoded_image.partition(",")
        if not separator or not header.startswith("data:image/") or not header.endswith(";base64"):
            raise ToolError(f"OCR returned an invalid extracted image on page {page_number}, image {image_number}.")
    if len(encoded) > ((max_bytes + 2) // 3) * 4:
        raise ToolError(f"OCR artifacts exceed max_artifact_bytes on page {page_number}, image {image_number}.")
    try:
        return base64.b64decode(encoded.encode("ascii"), validate=True)
    except (binascii.Error, UnicodeEncodeError):
        raise ToolError(
            f"OCR returned invalid extracted image Base64 on page {page_number}, image {image_number}."
        ) from None


def image_extension(content: bytes) -> str:
    extensions = {
        MediaType.PNG: "png",
        MediaType.JPEG: "jpg",
        MediaType.GIF: "gif",
        MediaType.WEBP: "webp",
    }
    media_type = sniff_media_type(content)
    extension = None if media_type is None else extensions.get(media_type)
    if extension is None:
        raise ToolError("OCR returned an extracted image with an unsupported format.")
    return extension


def format_tool_result(
    source_path: str, artifact_root: str, manifest: OCRArtifactManifest, settings: DocumentOCRSettings
) -> str:
    pages_directory = posixpath.join(artifact_root, "pages")
    images_directory = posixpath.join(artifact_root, "images")
    manifest_path = posixpath.join(artifact_root, "manifest.json")
    image_count = sum(image.status == "available" for page in manifest.pages for image in page.images)
    receipt_lines = [
        f"OCR completed for {source_path}.",
        f"- Pages: {len(manifest.pages)} ({pages_directory})",
        f"- Extracted images: {image_count}",
    ]
    if image_count:
        receipt_lines.append(f"- Images: {images_directory}")
    receipt_lines.extend(
        [
            f"- Transcript: {manifest.transcript_path}",
            f"- Manifest: {manifest_path}",
        ]
    )
    receipt = "\n".join(receipt_lines)
    available_bytes = max(
        0,
        settings.max_output_bytes - len(receipt.encode("utf-8")) - len(_SECTION_SEPARATOR.encode("utf-8")),
    )
    if manifest.transcript_bytes <= available_bytes:
        return truncate_utf8(f"{receipt}{_SECTION_SEPARATOR}{manifest.transcript_preview}", settings.max_output_bytes)

    instructions = (
        "The OCR transcript is large. Search the pages directory with grep, or call read_file on an individual page."
    )
    envelope_bytes = len(
        f"{receipt}{_SECTION_SEPARATOR}{instructions}\n<truncated-output>\n\n</truncated-output>".encode()
    )
    preview_bytes = min(settings.preview_bytes, max(0, settings.max_output_bytes - envelope_bytes))
    preview = truncate_utf8(manifest.transcript_preview, preview_bytes)
    result = f"{receipt}{_SECTION_SEPARATOR}{instructions}\n<truncated-output>\n{preview}\n</truncated-output>"
    return truncate_utf8(result, settings.max_output_bytes)


def _resolve_artifact_root(ctx: ToolCallbackContext, root: str) -> str:
    """Where the driver writes ``root``'s files: a managed sandbox relocates every root it is given."""

    resolve_root = getattr(bound_sandbox_port(ctx.sandbox), "resolve_files_root", None)
    actual_root = resolve_root(root) if callable(resolve_root) else None
    return actual_root if isinstance(actual_root, str) else _written_roots.get(root, root)


async def _read_cached_manifest(
    ctx: ToolCallbackContext,
    artifact_root: str,
    source_sha256: str,
    settings: DocumentOCRSettings,
) -> OCRArtifactManifest | None:
    """The manifest of complete, unchanged artifacts of this document, or ``None`` to OCR it again.

    Only a missing or invalid cache is a miss: any other read failure fails the call, so a transient error never
    pays for a second OCR.
    """

    try:
        manifest_content = await ctx.sandbox.read_file(
            posixpath.join(artifact_root, "manifest.json"), max_bytes=settings.max_manifest_bytes
        )
        manifest = OCRArtifactManifest.model_validate_json(manifest_content)
        _validate_manifest_paths(manifest, artifact_root)
        transcript = await ctx.sandbox.read_file(manifest.transcript_path, max_bytes=settings.max_artifact_bytes)
        transcript_text = transcript.decode("utf-8")
    except (FileNotFoundError, ValueError):
        return None
    except Exception as error:
        if is_sandbox_lost_error(error):
            raise
        raise ToolError(
            f"Could not read the saved OCR results in {artifact_root} ({type(error).__name__}). "
            "Call ocr_document again."
        ) from None
    if manifest.source_sha256 != source_sha256:
        return None
    if len(transcript) != manifest.transcript_bytes or hashlib.sha256(transcript).hexdigest() != (
        manifest.transcript_sha256
    ):
        return None
    if manifest.transcript_preview != truncate_utf8(transcript_text, settings.max_output_bytes):
        return None
    return manifest


async def _process(
    content: bytes,
    media_type: MediaType,
    model: str,
    settings: DocumentOCRSettings,
    client_factory: MistralClientFactory,
) -> mistralai_models.OCRResponse:
    data_url = f"data:{media_type.value};base64,{base64.b64encode(content).decode('ascii')}"
    document: mistralai_models.DocumentURLChunk | mistralai_models.ImageURLChunk = (
        mistralai_models.DocumentURLChunk(document_url=data_url)
        if media_type is MediaType.PDF
        else mistralai_models.ImageURLChunk(image_url=data_url)
    )
    try:
        async with client_factory() as client:
            return await client.ocr.process_async(
                model=model,
                document=document,
                include_image_base64=media_type is MediaType.PDF,
                timeout_ms=max(1, int(settings.timeout_seconds * 1000)),
            )
    except MistralError as error:
        # The response body can echo the request; the status is enough for the model to decide.
        raise ToolError(f"OCR request failed (HTTP {error.status_code}).") from None
    except Exception as error:
        raise ToolError(f"OCR request failed ({type(error).__name__}).") from None


async def _write_artifacts(ctx: ToolCallbackContext, root: str, files: list[ResolvedFile]) -> str:
    """Replace what ``root`` holds with ``files``, read-only, and return where the driver put them."""

    port = bound_sandbox_port(ctx.sandbox)
    key = uuid4().hex
    _artifact_resolver.pending[key] = tuple(files)
    register_file_resolver(_ARTIFACT_RESOLVER, _artifact_resolver)
    try:
        written = await port.write_files(
            SandboxWriteFilesRequest(root=root, source=FileSource(resolver=_ARTIFACT_RESOLVER, refs=key), replace=True)
        )
    except Exception as error:
        if is_sandbox_lost_error(error):
            raise
        raise ToolError(
            f"Could not save the OCR results in the sandbox ({type(error).__name__}). Call ocr_document again."
        ) from None
    finally:
        del _artifact_resolver.pending[key]
    return written.root


def _append_artifact_file(
    files: list[ResolvedFile],
    path: str,
    content: bytes,
    current_bytes: int,
    max_bytes: int,
) -> int:
    next_bytes = current_bytes + len(content)
    if next_bytes > max_bytes:
        raise ToolError(f"OCR artifacts exceed max_artifact_bytes={max_bytes}.")
    files.append(ResolvedFile(path=path, content=content, read_only=True))
    return next_bytes


def _validate_manifest_paths(manifest: OCRArtifactManifest, artifact_root: str) -> None:
    if not manifest.pages:
        raise ValueError("Cached OCR manifest has no pages")
    if manifest.transcript_path != posixpath.join(artifact_root, "transcript.md"):
        raise ValueError("Cached OCR manifest has an invalid transcript path")
    pages_root = posixpath.join(artifact_root, "pages")
    images_root = posixpath.join(artifact_root, "images")
    for page in manifest.pages:
        _require_child_path(page.path, pages_root)
        for image in page.images:
            if image.path is not None:
                _require_child_path(image.path, images_root)


def _require_child_path(path: str, root: str) -> None:
    normalized = posixpath.normpath(path)
    if normalized != path or posixpath.commonpath([root, normalized]) != root or normalized == root:
        raise ValueError("Cached OCR manifest contains a path outside its artifact directory")
