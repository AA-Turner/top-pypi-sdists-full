"""One admission's explicit output counts. One stream is one provider.complete call."""

from collections.abc import AsyncIterator, Awaitable, Callable

from ...completion.models import (
    CompletionRequest,
    CompletionRequestDescription,
    CompletionStreamItem,
    CompletionUsage,
)
from ...completion.provider import (
    CompletionProvider,
    DescribedCompletionProvider,
    describe_completion_request,
)
from ...observability import _OutputTokenCoverage


class ObservedStreams(DescribedCompletionProvider):
    """Count started completion streams and explicit output-token reports for one admission."""

    def __init__(
        self,
        provider: CompletionProvider,
        on_finished: Callable[[CompletionUsage | None, bool], Awaitable[None]] | None,
    ) -> None:
        self._provider = provider
        self._on_finished = on_finished
        self._started = 0
        self._reported = 0
        self.tokens: int | None = None

    def describe_request(self, request: CompletionRequest) -> CompletionRequestDescription:
        return describe_completion_request(self._provider, request)

    def complete(self, request: CompletionRequest) -> AsyncIterator[CompletionStreamItem]:
        # Return the original stream: do not alter its lifetime, cancellation or close semantics.
        self._started += 1
        return self._provider.complete(request)

    async def finished(self, usage: CompletionUsage | None, final: bool) -> None:
        # Completion execution reports usage before the assembler decides on a retry. A cut-off
        # call's usage is not final: it never reported its output count.
        if final and usage is not None and "output_tokens" in usage.model_fields_set:
            self._reported += 1
            self.tokens = (
                usage.output_tokens if self.tokens is None else self.tokens + usage.output_tokens
            )
        if self._on_finished is not None:
            await self._on_finished(usage, final)

    @property
    def coverage(self) -> _OutputTokenCoverage:
        if not self._reported:
            return "missing"
        return "complete" if self._reported == self._started else "partial"
