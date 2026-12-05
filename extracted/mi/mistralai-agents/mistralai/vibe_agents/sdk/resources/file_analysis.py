"""The file analysis tools, ``experimental.pattern.tool.analyze_image`` and ``experimental.pattern.tool.ocr_document``.

An author lists them in ``tools=``: an uploaded image or PDF reaches the sandbox as bytes the model cannot read as
text, and so does an image the agent makes there. Each tool reads its file through the Session's sandbox, which
only a ``MistralSandbox`` gives a tool call, and calls Mistral as the session user, so the agent runs on behalf of
that user.

``analyze_image_tool(model)`` and ``ocr_document_tool(model)`` give the same tools on another model, for a deployment
that does not serve the default one; ``analyze_image_tool(model, with_ocr_document=False)`` gives an ``analyze_image``
that never sends the model to ``ocr_document``, for an agent without it.
"""

import functools
from collections.abc import Awaitable, Callable
from typing import Any

from mistralai.vibe_agents.sdk.authoring.contracts import ToolCallbackContext, _mark_acts_for_user
from mistralai.vibe_agents.sdk.authoring.tool import PythonTool, tool
from mistralai.vibe_agents.sdk.authoring.tool_definition import ToolAnnotations
from mistralai.vibe_agents.sdk.resources.analyze_image import (
    ANALYZE_IMAGE_DESCRIPTION,
    ANALYZE_IMAGE_DESCRIPTION_WITHOUT_OCR,
    ANALYZE_IMAGE_MODEL,
    ANALYZE_IMAGE_TOOL_NAME,
    AnalyzeImageArgs,
    run_analyze_image,
)
from mistralai.vibe_agents.sdk.resources.ocr_document import (
    OCR_DOCUMENT_DESCRIPTION,
    OCR_DOCUMENT_MODEL,
    OCR_DOCUMENT_TOOL_NAME,
    OCRDocumentArgs,
    run_ocr_document,
)
from mistralai.vibe_agents.sdk.resources.tools import _mark_reaches_sandbox


@tool(
    name=ANALYZE_IMAGE_TOOL_NAME,
    description=ANALYZE_IMAGE_DESCRIPTION,
    input_schema=AnalyzeImageArgs,
    model_access="direct",
    annotations=ToolAnnotations(read_only_hint=True),
)
async def analyze_image(ctx: ToolCallbackContext, /, args: AnalyzeImageArgs) -> str:
    """Experimental: answer a question about a PNG, JPEG, GIF or WebP image in the sandbox, with a vision model.

    Give it to the agent in ``tools=``: ``agents.Agent(environment=agents.MistralSandbox(),
    tools=[experimental.pattern.tool.analyze_image])``. It works on a deployed or served agent only:
    ``agents deploy`` and ``agents serve`` refuse it without a ``MistralSandbox``, and the agent runs on behalf of
    the session user, as whom each call asks ``mistral-large-4``. A failed call raises ``agents.ToolError``, so the
    model reads what to do next, such as calling ``ocr_document`` for a PDF.

    Args:
        ctx: The call's context, whose sandbox the tool reads the file from.
        args: The model's arguments: the image's sandbox ``path`` and the ``question`` to answer.
    """

    return await _analyze_image_with(ANALYZE_IMAGE_MODEL, True, ctx, args=args)


@tool(
    name=OCR_DOCUMENT_TOOL_NAME,
    description=OCR_DOCUMENT_DESCRIPTION,
    input_schema=OCRDocumentArgs,
    model_access="direct",
)
async def ocr_document(ctx: ToolCallbackContext, /, args: OCRDocumentArgs) -> str:
    """Experimental: extract the text and images of a PDF or an image in the sandbox with ``mistral-ocr-4-1``.

    Give it to the agent in ``tools=``, as ``experimental.pattern.tool.analyze_image``, with the same requirements.
    The tool writes the transcript, one Markdown file per page and the extracted images into the sandbox, read-only,
    and returns their paths and a preview. The same document again reuses them without a second OCR call.

    Args:
        ctx: The call's context, whose sandbox the tool reads the file from.
        args: The model's arguments: the document's sandbox ``path``.
    """

    return await _ocr_document_with(OCR_DOCUMENT_MODEL, ctx, args=args)


async def _analyze_image_with(
    model: str, with_ocr_document: bool, ctx: ToolCallbackContext, /, args: AnalyzeImageArgs
) -> str:
    return await run_analyze_image(ctx, args, model=model, with_ocr_document=with_ocr_document)


async def _ocr_document_with(model: str, ctx: ToolCallbackContext, /, args: OCRDocumentArgs) -> str:
    return await run_ocr_document(ctx, args, model=model)


_mark_acts_for_user(_mark_reaches_sandbox(analyze_image))
_mark_acts_for_user(_mark_reaches_sandbox(ocr_document))

# One tool per variant, built once: agents of a tree that list the same one share its binding.
_VARIANTS: dict[tuple[object, ...], PythonTool[..., Any]] = {}


def analyze_image_tool(model: str, *, with_ocr_document: bool = True) -> PythonTool[..., Any]:
    """``analyze_image`` asking ``model``; ``analyze_image`` itself for ``ANALYZE_IMAGE_MODEL`` with ``ocr_document``.

    Pass ``with_ocr_document=False`` for an agent without ``ocr_document``: neither the description nor a PDF's
    error then names it, and both say to extract a PDF's text in the sandbox instead.
    """

    if model == ANALYZE_IMAGE_MODEL and with_ocr_document:
        return analyze_image
    description = ANALYZE_IMAGE_DESCRIPTION if with_ocr_document else ANALYZE_IMAGE_DESCRIPTION_WITHOUT_OCR
    return _variant(analyze_image, _analyze_image_with, (model, with_ocr_document), description=description)


def ocr_document_tool(model: str) -> PythonTool[..., Any]:
    """``ocr_document`` calling ``model``; ``ocr_document`` itself for ``OCR_DOCUMENT_MODEL``."""

    if model == OCR_DOCUMENT_MODEL:
        return ocr_document
    return _variant(ocr_document, _ocr_document_with, (model,), description=ocr_document.description)


def _variant(
    default_tool: PythonTool[..., Any],
    handler: Callable[..., Awaitable[str]],
    bound_args: tuple[str | bool, ...],
    *,
    description: str,
) -> PythonTool[..., Any]:
    """``default_tool`` with ``bound_args`` (its model first) bound before the context, and ``description``."""

    if not bound_args[0]:
        raise ValueError(f"{default_tool.name} needs a model")
    key = (default_tool.name, *bound_args)
    built = _VARIANTS.get(key)
    if built is None:
        # Bound first, so the tool's function takes the context and the arguments, as the default's.
        bound = functools.partial(handler, *bound_args)
        for attribute in ("__module__", "__name__", "__qualname__", "__doc__"):
            setattr(bound, attribute, getattr(default_tool, attribute))
        built = _VARIANTS[key] = _mark_acts_for_user(
            _mark_reaches_sandbox(
                tool(
                    bound,
                    name=default_tool.name,
                    description=description,
                    input_schema=default_tool.input_model,
                    model_access=default_tool.model_access,
                    annotations=default_tool.tool_definition.annotations,
                )
            )
        )
    return built


__all__ = ["analyze_image", "analyze_image_tool", "ocr_document", "ocr_document_tool"]
