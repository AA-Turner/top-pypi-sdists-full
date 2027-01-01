"""Send a model reply to the user one sentence at a time, as it is written.

The model writes a reply token by token. :class:`SentenceChannel` collects the
tokens into sentences. Once a sentence is complete it is handed to a ``deliver``
function, which runs the outgoing hook, and only an accepted sentence is sent on
to the real channel. Sentences wait here, in the
engine, until they are accepted, so the channel never has to hold or take back
text.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Awaitable, Callable, Optional, Protocol, Union

import structlog

from rasa.mantle.hooks.outgoing_message import OutgoingMessageDecision

if TYPE_CHECKING:
    from rasa.api.channels._response import ResponseWriter

structlogger = structlog.get_logger()

LOG_SENTENCE_SEGMENTER_FAILED = "mantle.orchestration.sentence_segmenter.failed"
SentenceSegmenter = Callable[[str], list[str]]
# The segmenter re-reads the held text on every token, so without a limit a
# reply with no sentence end costs more per token the longer it gets, and its
# text stays unchecked until the reply ends.
OUTGOING_SENTENCE_MAX_CHARS = 240
SentenceDelivery = Callable[[str], Awaitable[OutgoingMessageDecision]]


def whole_reply_is_one_sentence(text: str) -> list[str]:
    """Segmenter for turns without one: the whole text is a single sentence."""
    return [text]


class SentenceAssembler:
    """Accumulate reply text and return the sentences that are finished.

    Joining the values that :meth:`push` and :meth:`flush` return, in order,
    gives back the reply text. A sentence can be whitespace only, such as the
    blank line the segmenter returns between paragraphs.

    A sentence is what the language segmenter returns. Tokens arrive one at a
    time, so the sentence being written is held until the segmenter starts a new
    one or the reply ends. The segmenter can still change a boundary when text
    arrives later, such as an initial in a name (``Albert I. Do`` then ``Albert
    I. Douglas``), so a model reply can split differently from the whole reply.
    A sentence longer than ``OUTGOING_SENTENCE_MAX_CHARS`` is cut after a space
    (or at the limit if it has none), so a long list or table with no sentence
    end is released in pieces. The text is never lost or reordered.
    """

    def __init__(self, segmenter: SentenceSegmenter) -> None:
        """Create an assembler that finds sentence ends with ``segmenter``."""
        self._segmenter = segmenter
        self._pending = ""

    def push(self, text: str) -> list[str]:
        """Add the next text of the reply and return the sentences now finished.

        The last sentence is always held, as it may still grow, and is at most
        ``OUTGOING_SENTENCE_MAX_CHARS`` long.

        Args:
            text: The next text of the model reply, as the provider sends it.
                May be empty.

        Returns:
            Finished sentences in reply order, each at most
            ``OUTGOING_SENTENCE_MAX_CHARS`` long. Empty if nothing is finished.
        """
        pending = self._pending + text
        if not pending:
            return []
        *finished, self._pending = _cut_long_sentences(self._segment(pending))
        return finished

    def flush(self) -> list[str]:
        """Return the held text at the end of the reply.

        Call once, after the last :meth:`push`. The assembler holds nothing
        afterwards.

        Returns:
            The remaining sentences in reply order. Empty if nothing is held.
        """
        pending, self._pending = self._pending, ""
        return self._segment(pending) if pending else []

    def _segment(self, text: str) -> list[str]:
        """Split *text* with the segmenter, failing open on an error.

        A segmenter failure must not drop the reply, so the text is released
        unsegmented (still cut to the limit) and later text is not segmented
        either. The fallback is per assembler, so it lasts for one reply only.
        """
        if self._segmenter is whole_reply_is_one_sentence:
            return [text]
        try:
            return self._segmenter(text)
        except Exception as exc:
            structlogger.warning(
                LOG_SENTENCE_SEGMENTER_FAILED, error_type=type(exc).__name__
            )
            self._segmenter = whole_reply_is_one_sentence
            return [text]


def _cut_long_sentences(sentences: list[str]) -> list[str]:
    """Cut every sentence longer than the limit, keeping the order."""
    return [piece for sentence in sentences for piece in _cut_to_limit(sentence)]


def _cut_to_limit(sentence: str) -> list[str]:
    """Cut *sentence* into pieces of at most ``OUTGOING_SENTENCE_MAX_CHARS``.

    A cut is made after the last space or newline inside the limit, so the
    whitespace stays with the piece it ends. A run with none is cut at the limit.
    """
    pieces: list[str] = []
    while len(sentence) > OUTGOING_SENTENCE_MAX_CHARS:
        window = sentence[:OUTGOING_SENTENCE_MAX_CHARS]
        last_space = max(window.rfind(" "), window.rfind("\n"))
        end = last_space + 1 if last_space > 0 else OUTGOING_SENTENCE_MAX_CHARS
        pieces.append(sentence[:end])
        sentence = sentence[end:]
    if sentence:
        pieces.append(sentence)
    return pieces


class OutputChunkChannel(Protocol):
    """The part of an output channel that receives the accepted sentences."""

    @property
    def supports_response_writer(self) -> bool:
        """Whether sentences go through :meth:`open_response`."""
        ...

    def open_response(self, recipient_id: str, **kwargs: Any) -> ResponseWriter:
        """Open a writer for one response."""
        ...

    async def send_response_chunk_start(self, recipient_id: str, **kwargs: Any) -> None:
        """Begin a response."""
        ...

    async def send_response_chunk(
        self, recipient_id: str, chunk: str, **kwargs: Any
    ) -> None:
        """Send one piece of a response."""
        ...

    async def send_response_chunk_end(self, recipient_id: str, **kwargs: Any) -> None:
        """End a response."""
        ...


class _WriterSink:
    """Deliver text through a response writer, as voice channels do."""

    def __init__(self, writer: ResponseWriter) -> None:
        self._writer = writer

    async def write(self, text: str) -> None:
        self._writer.write(text)

    async def end(self, **kwargs: Any) -> None:
        if kwargs.get("interrupted", False):
            self._writer.interrupt()
        else:
            self._writer.finish()


class _ChunkSink:
    """Deliver text through the channel's chunk calls."""

    def __init__(
        self, channel: OutputChunkChannel, recipient_id: str, kwargs: dict[str, Any]
    ) -> None:
        self._channel = channel
        self._recipient_id = recipient_id
        self._kwargs = kwargs

    async def write(self, text: str) -> None:
        await self._channel.send_response_chunk(
            self._recipient_id, text, **self._kwargs
        )

    async def end(self, **kwargs: Any) -> None:
        await self._channel.send_response_chunk_end(
            self._recipient_id, **{**self._kwargs, **kwargs}
        )


ResponseSink = Union[_WriterSink, _ChunkSink]


async def open_response_sink(
    channel: OutputChunkChannel,
    recipient_id: str,
    start_kwargs: dict[str, Any],
    *,
    follow_kwargs: Optional[dict[str, Any]] = None,
) -> ResponseSink:
    """Start a response on *channel*, through a writer when it has one.

    Args:
        channel: The channel the response is sent on.
        recipient_id: The conversation the response is sent to.
        start_kwargs: Passed when the response starts.
        follow_kwargs: Also passed with every chunk and with the end of the
            response, on channels that use the chunk calls.
    """
    if channel.supports_response_writer:
        return _WriterSink(channel.open_response(recipient_id, **start_kwargs))
    await channel.send_response_chunk_start(recipient_id, **start_kwargs)
    return _ChunkSink(channel, recipient_id, follow_kwargs or {})


class SentenceChannel:
    """Output channel for provider tokens that checks each sentence before sending it.

    Tokens wait in a :class:`SentenceAssembler` until a sentence is finished.
    ``deliver`` runs the outgoing hook on each sentence, as the assembler
    returned it, and the channel sends the text it returns. A rejected
    decision stops the reply: nothing after it is checked or sent, and the
    tokens the provider still writes are dropped. An empty text drops that
    sentence and keeps going. Once the turn is cancelled, nothing more is hooked
    or sent; a hook already running finishes, and its sentence is dropped. The
    reply is stripped at both ends, as a model reply is stripped when it is not
    streamed, so leading whitespace never opens a response and the last sentence
    has no trailing whitespace.

    The provider speaks the chunk protocol to this channel. The response is
    opened on the real channel lazily, with the first sentence that is sent, so
    a reply with nothing to say opens no response. After a rejection the
    sentences already sent end as a finished response, so the user still hears
    them. A cancel or a failed stream ends the response as interrupted, with or
    without a rejection.
    """

    supports_response_writer = False

    def __init__(
        self,
        output_channel: OutputChunkChannel,
        assembler: SentenceAssembler,
        deliver: SentenceDelivery,
        is_cancelled: Callable[[], bool],
    ) -> None:
        """Wrap *output_channel*; *deliver* checks each sentence before it is sent."""
        self._output_channel = output_channel
        self._deliver = deliver
        self._is_cancelled = is_cancelled
        self._assembler = assembler
        self._start_kwargs: dict[str, Any] = {}
        self._sink: Optional[ResponseSink] = None
        self._sent: list[str] = []
        self._received_text = False
        self._at_reply_start = True
        self._rejection: Optional[OutgoingMessageDecision] = None
        self._finished = False

    @property
    def received_text(self) -> bool:
        """Whether the provider has sent any text to this channel."""
        return self._received_text

    @property
    def is_finished(self) -> bool:
        """Whether the provider has ended this reply."""
        return self._finished

    @property
    def rejection(self) -> Optional[OutgoingMessageDecision]:
        """The decision that rejected a sentence of this reply, if one did."""
        return self._rejection

    @property
    def sent_text(self) -> str:
        """The accepted text that has been sent, in reply order."""
        return "".join(self._sent).strip()

    async def send_response_chunk_start(self, recipient_id: str, **kwargs: Any) -> None:
        """Keep the start arguments for the first sentence that is sent."""
        self._start_kwargs = kwargs

    async def send_response_chunk(
        self, recipient_id: str, chunk: str, **kwargs: Any
    ) -> None:
        """Split a provider token into sentences and send each one that completes."""
        self._received_text = True
        if self._rejection is not None or self._is_cancelled():
            return
        await self._send(recipient_id, self._assembler.push(chunk))

    async def send_response_chunk_end(self, recipient_id: str, **kwargs: Any) -> None:
        """End the reply once. An ``interrupted`` end drops the held text."""
        if self._finished:
            return
        self._finished = True
        if self._is_cancelled():
            kwargs = {**kwargs, "interrupted": True}
        try:
            if not kwargs.get("interrupted", False) and self._rejection is None:
                held = self._assembler.flush()
                if held:
                    held[-1] = held[-1].rstrip()
                await self._send(recipient_id, held)
        finally:
            if self._sink is not None:
                await self._sink.end(**kwargs)

    async def _send(self, recipient_id: str, sentences: list[str]) -> None:
        for sentence in sentences:
            if self._is_cancelled():
                return
            if self._at_reply_start:
                sentence = sentence.lstrip()
            if not sentence:
                continue
            self._at_reply_start = False
            decision = await self._deliver(sentence)
            if self._is_cancelled():
                return
            if decision.rejected:
                self._rejection = decision
                return
            if decision.text:
                await self._write(recipient_id, decision.text)

    async def _write(self, recipient_id: str, text: str) -> None:
        if self._sink is None:
            self._sink = await open_response_sink(
                self._output_channel, recipient_id, self._start_kwargs
            )
        await self._sink.write(text)
        self._sent.append(text)
