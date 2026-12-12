"""Aggregate one ordered provider stream into the authoritative Core result."""

from ...core import protocol as core_protocol
from ..content import says_nothing
from ..image_sources import strip_image_sources
from ..logging import get_logger
from .models import (
    CONTENT_FILTER_REASON,
    EMPTY_REPLY_REASON,
    CompletionError,
    CompletionFailure,
    CompletionFinishReason,
    CompletionPurpose,
    CompletionUsage,
    ModelAssistantContentDelta,
    ModelCompletionDelta,
    ModelReasoningRedactedDelta,
    ModelReasoningSummaryDelta,
    ModelReasoningTextDelta,
    ModelToolCallArgumentsDelta,
    ModelToolCallStartedDelta,
)
from .profile import NO_USAGE_MESSAGE

EMPTY_REPLY_ACCEPTED_EVENT = "harness.empty_reply_accepted"

logger = get_logger(__name__)


class CompletionResultAssembler:
    """Accumulate deltas in provider order and reject invalid tool-call streams."""

    def __init__(self, *, purpose: CompletionPurpose) -> None:
        self._purpose = purpose
        self._parts: list[core_protocol.CompletionResultPart] = []
        self._tool_call_indexes: dict[str, int] = {}

    def push(self, delta: ModelCompletionDelta) -> None:
        match delta:
            case ModelAssistantContentDelta(content=content):
                for block in content:
                    self._push_content(block)
            case ModelReasoningTextDelta(text=text, meta=meta):
                self._push_reasoning(
                    core_protocol.ReasoningTextContent(text=text),
                    meta=meta,
                )
            case ModelReasoningSummaryDelta(summary=summary):
                self._push_reasoning(core_protocol.ReasoningSummaryContent(text=summary))
            case ModelReasoningRedactedDelta(data=data, meta=meta):
                self._push_reasoning(core_protocol.ReasoningRedactedContent(data=data), meta=meta)
            case ModelToolCallStartedDelta(call_id=call_id, name=name, meta=meta):
                if call_id in self._tool_call_indexes:
                    raise RuntimeError(f"duplicate model tool call ID {call_id!r}")
                self._tool_call_indexes[call_id] = len(self._parts)
                self._parts.append(
                    core_protocol.CompletionResultToolCallPart.model_validate(
                        {
                            "id": call_id,
                            "name": name,
                            "arguments_json": "",
                            **({} if meta is None else {"_meta": meta}),
                        }
                    )
                )
            case ModelToolCallArgumentsDelta(
                call_id=call_id,
                json_fragment=json_fragment,
            ):
                index = self._tool_call_indexes.get(call_id)
                if index is None:
                    raise RuntimeError(
                        f"model tool call arguments arrived before call {call_id!r} started"
                    )
                part = self._parts[index]
                if not isinstance(part, core_protocol.CompletionResultToolCallPart):
                    raise TypeError(f"model tool call {call_id!r} is not available")
                self._parts[index] = part.model_copy(
                    update={"arguments_json": part.arguments_json + json_fragment}
                )

    def finish(
        self,
        *,
        finish_reason: CompletionFinishReason,
        usage: CompletionUsage | None,
    ) -> core_protocol.CompletionResult:
        if usage is None:
            # Compaction reads the reported input tokens, so a reply without them fails.
            raise CompletionError(CompletionFailure(kind="provider", message=NO_USAGE_MESSAGE))
        # The filter can stop a reply anywhere, inside its answer or a tool call: what came
        # before is not a reply to keep, and an empty one is a refusal, not an empty reply.
        # Another attempt is mostly filtered again, as Anthropic's `refusal` is declined again.
        if finish_reason == "content_filter":
            raise CompletionError(
                CompletionFailure(
                    kind="incomplete",
                    message="The model provider's content filter stopped the reply.",
                    retryable=False,
                    details={"reason": CONTENT_FILTER_REASON},
                )
            )
        parts = self._parts
        # An agent may end its turn with no text, as a wake with nothing to say does: a reply
        # that stops, or is cut off at its output limit (Core recovers it), is the result. A
        # reply that names a tool call but has nothing to show is retried, and so is a
        # compaction reply with no part: Core checks a summary with one part itself.
        blank = says_nothing(parts)
        if self._purpose == "agent" and blank and finish_reason in ("stop", "length"):
            # One line per accepted empty end, so every host can count the turns that end silent.
            logger.info(
                EMPTY_REPLY_ACCEPTED_EVENT,
                finish_reason=finish_reason,
                part_count=len(parts),
            )
            # Core takes a reply only with a part: one with none carries a single empty text.
            parts = parts or [core_protocol.TextContentBlock(text="")]
        elif not parts or (self._purpose == "agent" and blank):
            raise CompletionError(
                CompletionFailure(
                    kind="incomplete",
                    message="The model returned an empty reply.",
                    retryable=True,
                    details={"reason": EMPTY_REPLY_REASON},
                )
            )
        return core_protocol.CompletionResult(
            parts=parts,
            finish_reason=finish_reason,
            usage=core_protocol.TokenUsage(
                input_tokens=usage.input_tokens,
                output_tokens=usage.output_tokens,
                total_tokens=usage.input_tokens + usage.output_tokens,
                cached_input_tokens=usage.cache_read_tokens,
                cache_write_tokens=usage.cache_write_tokens,
                reasoning_tokens=usage.reasoning_tokens,
            ),
        )

    def _push_content(self, block: core_protocol.ContentBlock) -> None:
        # Only the Runtime names a source image, never a model.
        [block] = strip_image_sources([block])
        previous = self._parts[-1] if self._parts else None
        if (
            isinstance(previous, core_protocol.TextContentBlock)
            and isinstance(block, core_protocol.TextContentBlock)
            and previous.annotations == block.annotations
            and previous.meta == block.meta
        ):
            self._parts[-1] = previous.model_copy(update={"text": previous.text + block.text})
            return
        self._parts.append(block)

    def _push_reasoning(
        self,
        content: core_protocol.ReasoningContent,
        *,
        meta: core_protocol.JsonObject | None = None,
    ) -> None:
        previous = self._parts[-1] if self._parts else None
        if not isinstance(previous, core_protocol.ReasoningPart) or previous.meta != meta:
            self._parts.append(
                core_protocol.ReasoningPart.model_validate(
                    {
                        "content": [content],
                        **({} if meta is None else {"_meta": meta}),
                    }
                )
            )
            return
        previous_content = previous.content[-1]
        if isinstance(previous_content, core_protocol.ReasoningTextContent) and isinstance(
            content, core_protocol.ReasoningTextContent
        ):
            self._parts[-1] = previous.model_copy(
                update={
                    "content": [
                        *previous.content[:-1],
                        previous_content.model_copy(
                            update={"text": previous_content.text + content.text}
                        ),
                    ]
                }
            )
            return
        self._parts[-1] = previous.model_copy(update={"content": [*previous.content, content]})


__all__ = ["CompletionResultAssembler"]
