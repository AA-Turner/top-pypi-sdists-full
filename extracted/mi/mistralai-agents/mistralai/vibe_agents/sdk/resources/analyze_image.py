"""The ``analyze_image`` tool: answer a question about an image in the Session's sandbox with a vision model.

It reads the image through ``ctx.sandbox``, sends it to a chat completion as a data URL, and returns bounded text
only: the image bytes never leave the activity that runs the tool, so they never reach a Temporal payload.

``file_analysis`` defines the tool, ``experimental.pattern.tool.analyze_image``, marked to reach the sandbox, so on a
deployed worker its activity gets the Session's sandbox, as ``materialize_resource``'s does.
"""

import base64
from contextlib import AbstractAsyncContextManager
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field

from mistralai.client import Mistral
from mistralai.client import models as mistralai_models
from mistralai.client.errors import MistralError
from mistralai.vibe.harness.runtime.completion.profile import (
    REASONING_LOWEST,
    WireFormat,
    find_known_model,
    wire_reasoning,
)
from mistralai.vibe_agents._internal.mistral_clients import MistralClientFactory
from mistralai.vibe_agents.sdk.authoring.contracts import ToolCallbackContext
from mistralai.vibe_agents.sdk.authoring.tool import DEFAULT_TOOL_NAMESPACE
from mistralai.vibe_agents.sdk.authoring.tool_errors import ToolError
from mistralai.vibe_agents.sdk.resources._sandbox_files import (
    MediaType,
    normalize_path,
    read_bounded,
    require_workspace,
    sniff_media_type,
    truncate_utf8,
)
from mistralai.workflows.core.auth.run_as import RunAs

ANALYZE_IMAGE_TOOL_NAME = "analyze_image"
# The id its calls carry, as ``PreToolCall.tool_id`` gives it: the tool has no namespace of its own.
ANALYZE_IMAGE_TOOL_ID = f"{DEFAULT_TOOL_NAMESPACE}.{ANALYZE_IMAGE_TOOL_NAME}"
_DESCRIPTION_PREFIX = (
    "Inspect visual details in a PNG, JPEG, GIF, or WebP image from the sandbox. "
    "Provide a focused question. For an upload:// link, call materialize_resource first and pass the path "
    "it returns. "
)
ANALYZE_IMAGE_DESCRIPTION = _DESCRIPTION_PREFIX + "For PDFs, call ocr_document first and analyze an extracted image."
# For an agent without ``ocr_document``: names no tool it lacks.
ANALYZE_IMAGE_DESCRIPTION_WITHOUT_OCR = (
    _DESCRIPTION_PREFIX + "It cannot read PDFs: extract a PDF's text with a command in the sandbox instead."
)
_PDF_ERROR = (
    "analyze_image cannot inspect PDFs directly. Call ocr_document first, then analyze an extracted image path."
)
_PDF_ERROR_WITHOUT_OCR = (
    "analyze_image cannot inspect PDFs. Extract the PDF's text with a command in the sandbox instead."
)
# The vision model ``experimental.pattern.tool.analyze_image`` asks, pinned as the SDK's default agent model is: a
# worker keeps its behaviour and cost until an SDK release moves it.
ANALYZE_IMAGE_MODEL = "mistral-large-4"

_SYSTEM_PROMPT = (
    "Answer the user's question using only visible evidence from the image. "
    "Be concise, precise, and say when a requested detail is not visible."
)


class ImageAnalysisSettings(BaseModel):
    """Limits of ``analyze_image``.

    The model is the caller's: ``experimental.pattern.tool.analyze_image`` asks ``ANALYZE_IMAGE_MODEL``.
    """

    model_config = ConfigDict(frozen=True)

    timeout_seconds: float = Field(default=120.0, gt=0.0)
    max_image_bytes: int = Field(default=12 * 1024 * 1024, gt=0)
    max_output_bytes: int = Field(default=16_000, gt=0)
    # mistral-large-4 always reasons, and reasoning counts against max_tokens: leave room for it and a 16 KB answer.
    max_tokens: int = Field(default=4_000, gt=0)
    # A model the harness's model table says does not reason gets this budget, for a concise answer.
    answer_max_tokens: int = Field(default=400, gt=0)
    max_question_chars: int = Field(default=8_000, gt=0)


class AnalyzeImageArgs(BaseModel):
    model_config = ConfigDict(extra="ignore")

    path: str = Field(
        min_length=1,
        description="Image path readable in the sandbox. Relative paths resolve from the workspace.",
    )
    question: str = Field(
        min_length=1,
        description="Focused question about visible content in the image.",
    )


def workflow_mistral_client() -> AbstractAsyncContextManager[Mistral]:
    """A Mistral client for one call, as the Session's user.

    ``RunAs.AUTO`` exchanges the execution's token for the user's credentials when the Workflow runs on behalf
    of a user; it fails outside a Workflow execution. ``ocr_document`` calls Mistral with it too.
    """

    # Imported here: the worker package imports the resource tools.
    from mistralai.vibe_agents.sdk.app.worker import model_clients  # noqa: PLC0415

    return model_clients.workflow_client(RunAs.AUTO)


async def run_analyze_image(
    ctx: ToolCallbackContext,
    args: AnalyzeImageArgs,
    *,
    model: str,
    settings: ImageAnalysisSettings | None = None,
    client_factory: MistralClientFactory | None = None,
    with_ocr_document: bool = True,
) -> str:
    """Read the image, ask ``model``, and return the answer as text of at most ``max_output_bytes``.

    Every failure the model can act on raises ``ToolError`` with a message it reads as written. Without
    ``with_ocr_document``, the agent has no ``ocr_document``, so a PDF's error does not send the model to it.
    """

    settings = settings or ImageAnalysisSettings()
    workspace = require_workspace(ctx, tool=ANALYZE_IMAGE_TOOL_NAME)
    question = args.question.strip()
    if not question:
        raise ToolError("analyze_image requires a non-empty question.")
    if len(question) > settings.max_question_chars:
        raise ToolError(f"analyze_image question exceeds {settings.max_question_chars} characters.")
    source_path = normalize_path(args.path, workspace, tool=ANALYZE_IMAGE_TOOL_NAME)
    content = await read_bounded(
        ctx,
        source_path,
        settings.max_image_bytes,
        tool=ANALYZE_IMAGE_TOOL_NAME,
        too_large=f"Images larger than {settings.max_image_bytes} bytes cannot be analyzed.",
    )
    media_type = _image_media_type(content, with_ocr_document=with_ocr_document)
    analysis = await _analyze(content, media_type, question, model, settings, client_factory or workflow_mistral_client)
    return format_tool_result(source_path, analysis, settings.max_output_bytes)


def format_tool_result(source_path: str, analysis: str, max_bytes: int) -> str:
    return truncate_utf8(f"Image analysis for {source_path}:\n\n{analysis}", max_bytes)


def _image_media_type(content: bytes, *, with_ocr_document: bool) -> MediaType:
    media_type = sniff_media_type(content)
    if media_type is MediaType.PDF:
        raise ToolError(_PDF_ERROR if with_ocr_document else _PDF_ERROR_WITHOUT_OCR)
    if media_type is None:
        raise ToolError("analyze_image supports only PNG, JPEG, GIF, and WebP images.")
    return media_type


async def _analyze(
    content: bytes,
    media_type: MediaType,
    question: str,
    model: str,
    settings: ImageAnalysisSettings,
    client_factory: MistralClientFactory,
) -> str:
    data_url = f"data:{media_type.value};base64,{base64.b64encode(content).decode('ascii')}"
    messages: list[
        mistralai_models.AssistantMessage
        | mistralai_models.SystemMessage
        | mistralai_models.ToolMessage
        | mistralai_models.UserMessage
    ] = [
        mistralai_models.SystemMessage(content=_SYSTEM_PROMPT),
        mistralai_models.UserMessage(
            content=[
                mistralai_models.ImageURLChunk(image_url=data_url),
                mistralai_models.TextChunk(text=question),
            ]
        ),
    ]
    effort, reasons = _reasoning(model)
    reasoning: dict[str, Any] = {}
    if effort is not None:
        reasoning["reasoning_effort"] = effort
    try:
        async with client_factory() as client:
            response = await client.chat.complete_async(
                model=model,
                messages=messages,
                max_tokens=settings.max_tokens if reasons else settings.answer_max_tokens,
                **reasoning,
                metadata={
                    "call_source": "vibe_agents",
                    "call_type": "image_analysis",
                    "completion_id": str(uuid4()),
                },
                timeout_ms=max(1, int(settings.timeout_seconds * 1000)),
            )
    except MistralError as error:
        # The response body can echo the request; the status is enough for the model to decide.
        raise ToolError(f"Image analysis request failed (HTTP {error.status_code}).") from None
    except Exception as error:
        raise ToolError(f"Image analysis request failed ({type(error).__name__}).") from None
    return _response_text(response)


def _reasoning(model: str) -> tuple[str | None, bool]:
    """The reasoning effort to send ``model``, or None to send no field, and whether it may reason.

    The effort is the least the harness's model table says ``model`` takes, as the harness asks for it: ``low`` for
    ``mistral-large-4``, which always reasons; ``none`` for a model that can stop, such as ``mistral-medium-3-5``; no
    field for a model without reasoning, such as ``mistral-large-2512``, which rejects every effort, or for one the
    table does not know. Only a model the table says does not reason then gets the answer-only budget: an unknown one,
    such as an on-premises alias, may still reason, and its reasoning counts against ``max_tokens``.
    """

    known = find_known_model(model)
    support = None if known is None else known.reasoning
    value = wire_reasoning(WireFormat.MISTRAL, None, support, REASONING_LOWEST)
    effort = value if isinstance(value, str) else None
    reasons = support is None or effort not in (None, "none")
    return effort, reasons


def _response_text(response: mistralai_models.ChatCompletionResponse) -> str:
    if not response.choices or response.choices[0].message is None:
        raise ToolError("Image analysis returned no message.")
    content = response.choices[0].message.content
    text = ""
    if isinstance(content, str):
        text = content.strip()
    elif isinstance(content, list):
        text = "\n".join(chunk.text.strip() for chunk in content if isinstance(chunk, mistralai_models.TextChunk))
    if not text:
        raise ToolError("Image analysis returned no text.")
    return text
