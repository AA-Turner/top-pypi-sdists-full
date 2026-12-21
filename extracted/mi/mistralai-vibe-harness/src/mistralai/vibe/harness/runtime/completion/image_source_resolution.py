"""Put the bytes of source images into a completion request.

A source image is an image whose bytes the platform holds, named by a URI
(``runtime/image_sources.py``). Core stores only that URI, so the conversation, and a
Workflow's history, never hold the bytes. A source image that reaches a request is a
``CompletionImageContentPart`` with a ``source`` and no data. Every completion resolves those
parts here, just before the request reaches the provider, so the bytes exist only in that
request.

Whoever serves a URI scheme registers its resolver once per process, such as the Agents SDK for
``upload://``. An image that no resolver serves, that its resolver says is gone, or whose URI is
malformed, reaches the model as text saying it is unavailable: a model that is shown nothing
makes something up. An image its resolver cannot read right now is retried internally a bounded
number of times with exponential backoff, all within the resolution time limit, before reaching
the model as that text: a source image never fails a Turn. So does one whose resolver does not
answer within the time limit. Each image read is held to the limits Core keeps an inline
image to (``normalize_image``). A request shows its most recent images within the policy's byte
limit; each older one reaches the model as text saying why (per-model image count limits belong
in Core, not here). Every image part's bytes count, each time it appears: a source image shown
twice, and an inline image. ``require_resolved`` refuses a request that still holds a source
image, or any image with no data, so none reaches a provider.
"""

import asyncio
import base64
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass
from functools import cache
from typing import TYPE_CHECKING, Literal, Protocol, TypeGuard

# Imported at module level so the module is also safe in a sandboxed workflow;
# production Harness workflows run unsandboxed (enforce_determinism=False).
try:
    from opentelemetry import metrics as _otel_metrics
except ImportError:  # OpenTelemetry is optional.
    _otel_metrics = None

from ...core import normalize_image
from ..image_sources import IMAGE_REFERENCE_URI_PARSERS
from ..logging import get_logger
from ..model import RuntimeModel
from .models import (
    CompletionImageContentPart,
    CompletionImageURL,
    CompletionMessage,
    CompletionRequest,
    CompletionTextContentPart,
    CompletionToolMessage,
    CompletionUserMessage,
    UnsupportedCompletionRequestError,
)
from .policy import (
    IMAGE_SOURCE_RETRIES,
    IMAGE_SOURCE_RETRY_DELAY_SECONDS,
    MAX_CONCURRENT_IMAGE_RESOLUTIONS,
    MAX_RESOLVED_IMAGE_BYTES,
)
from .providers.utils import split_base64_data_uri

if TYPE_CHECKING:
    from opentelemetry.metrics import Counter, Histogram

logger = get_logger(__name__)

_METER_NAME = "mistralai.vibe.harness"
IMAGE_RESOLUTION_OUTCOMES_METRIC = "agents_platform.agent_runtime.completion.image_source.outcomes"
"""OpenTelemetry counter recording image resolution and degradation outcomes."""

IMAGE_RESOLUTION_DURATION_METRIC = (
    "agents_platform.agent_runtime.completion.image_source.duration_seconds"
)
"""OpenTelemetry histogram recording completion-time image source resolution duration."""

_IMAGE_RESOLUTION_DURATION_BUCKETS: tuple[float, ...] = (
    0.005,
    0.01,
    0.025,
    0.05,
    0.1,
    0.25,
    0.5,
    1.0,
    2.5,
    5.0,
    10.0,
    30.0,
    60.0,
)


def _loop_time() -> float:
    return asyncio.get_running_loop().time()


type ImageResolutionStatus = Literal["ok", "degraded"]

type ImageResolutionOutcome = Literal[
    "resolved",
    "over_bytes",
    "no_data",
    "no_resolver",
    "malformed",
    "timeout",
    "resolver_error",
    "unavailable",
    "unavailable_retryable",
    "normalize_failed",
]


@dataclass(frozen=True, slots=True)
class _Instruments:
    outcomes: "Counter"
    duration_seconds: "Histogram"


@cache
def _instruments() -> _Instruments | None:
    if _otel_metrics is None:
        return None
    meter = _otel_metrics.get_meter(_METER_NAME)
    return _Instruments(
        outcomes=meter.create_counter(
            IMAGE_RESOLUTION_OUTCOMES_METRIC,
            unit="{image}",
            description="Completion image resolution and degradation outcomes.",
        ),
        duration_seconds=meter.create_histogram(
            IMAGE_RESOLUTION_DURATION_METRIC,
            unit="s",
            description=(
                "Wall-clock duration of completion-time source image resolution "
                "(including retries and normalization), recorded only when a request "
                "contains at least one source image."
            ),
            explicit_bucket_boundaries_advisory=list(_IMAGE_RESOLUTION_DURATION_BUCKETS),
        ),
    )


@dataclass(frozen=True, slots=True)
class _EncodedImage:
    data_b64: str
    media_type: str


@dataclass(frozen=True, slots=True)
class _ResolvedOutcome:
    resolution: "_EncodedImage | ImageUnavailable"
    outcome: ImageResolutionOutcome


class ResolvedImage(RuntimeModel):
    """The raw bytes of an image and their media type."""

    data: bytes
    media_type: str


class ImageUnavailable(RuntimeModel):
    """An image that cannot be read. ``message`` reaches the model in its place.

    A ``retryable`` one cannot be read right now, so resolution may retry it within its time
    limit, such as after a transient failure of the service that holds it. Once retries are
    spent or the time limit expires, ``message`` reads as part of the conversation, not as a
    tool error: the model sees it where the image would be.
    """

    message: str
    retryable: bool = False


type ImageSourceResolution = ResolvedImage | ImageUnavailable


class ImageSourceResolver(Protocol):
    async def __call__(self, uri: str, *, session_id: str | None) -> ImageSourceResolution: ...


_RESOLVERS: dict[str, ImageSourceResolver] = {}


def register_image_source_resolver(scheme: str, resolver: ImageSourceResolver) -> None:
    """Resolve the source images whose URI has ``scheme`` in every completion of this process.

    A scheme keeps one resolver for the life of the process. Registering the same resolver again
    does nothing. Only a trusted caller makes a source image, per call
    (``to_core_content(image_reference_schemes=...)``), such as the Agents SDK's own resource
    tools: a registry for every Session of the process is safe, because content no trusted caller
    made never holds a source image other than a web image, which never reaches a resolver: the
    request already holds its link (``content.web_image_link``).
    """

    key = scheme.strip().lower()
    if not key:
        raise ValueError("image source scheme must not be blank")
    current = _RESOLVERS.get(key)
    if current is not None and current is not resolver:
        raise ValueError(f"another image source resolver is already registered for {scheme!r}")
    _RESOLVERS[key] = resolver


async def resolve_image_sources[RequestT: CompletionRequest](
    request: RequestT,
    *,
    session_id: str | None = None,
    timeout_seconds: float | None = None,
    max_bytes: int = MAX_RESOLVED_IMAGE_BYTES,
    max_concurrent: int = MAX_CONCURRENT_IMAGE_RESOLUTIONS,
    retry_attempts: int = IMAGE_SOURCE_RETRIES,
    retry_delay_seconds: float = IMAGE_SOURCE_RETRY_DELAY_SECONDS,
) -> RequestT:
    """``request`` with each source image replaced by its bytes, or by text.

    The request holds at most ``max_bytes`` of base64 image data together: its most recent
    image parts. Each image part's bytes count, in every message, each time it appears: a
    source image the conversation shows twice counts twice, since the provider receives them
    twice; an inline ``data:`` image counts too. Each older image past the byte limit becomes
    text saying why it is not shown, and a source image that newer inline images already push
    past ``max_bytes`` is not read. Each distinct source image that could fit is read once,
    for ``session_id``, at most ``max_concurrent`` at a time, and held to the limits Core keeps
    an inline image to (1540 px, 5 MiB of base64): one that cannot be brought within them
    becomes its unavailable text.

    An image that cannot be read right now is retried internally up to ``retry_attempts`` times
    with exponential backoff (``retry_delay_seconds * 2**retry_index``), keeping images already
    resolved in the same request so they are never fetched or normalized twice. Only retryable
    images that could still fit within ``max_bytes`` are retried: one whose newer images already
    fill ``max_bytes`` would be left out even once read, so no retry is spent on it. The entire
    resolution loop — all fetches and backoffs — is bounded by ``timeout_seconds`` (None waits
    for every resolver); if a retry backoff would reach or pass the deadline, retrying stops
    immediately and remaining unread images degrade to their unavailable text. A resolver that
    raises, or returns something other than a ``ResolvedImage`` or an ``ImageUnavailable``,
    counts as one that cannot read the image right now, unless it raises ``ValueError``, which
    says the URI is malformed: no retry reads it. One still running when the time limit expires
    is cancelled and becomes unavailable text; no resolution outlives the call. An inline image
    that already holds no data (such as from an MCP tool result) also becomes text saying it is
    unavailable, so it neither reaches a provider nor fails every later Turn. A request within
    ``max_bytes`` and without a source or empty image is returned as it is, and no resolver is
    called.
    """

    # Every image part's bytes count, each time it appears, since that is what the provider
    # receives and what its limits count. Empty inline images never reach the provider, and a
    # source image that newer inline images already push past ``max_bytes`` cannot fit either.
    candidates: list[tuple[_Place, CompletionImageContentPart]] = []
    replacements: dict[_Place, CompletionImageContentPart | CompletionTextContentPart] = {}
    outcomes: dict[ImageResolutionOutcome, int] = {}
    degraded: dict[ImageResolutionOutcome, int] = {}
    started: float | None = None
    source_degraded = False

    def record(outcome: ImageResolutionOutcome, *, is_degraded: bool) -> None:
        outcomes[outcome] = outcomes.get(outcome, 0) + 1
        if is_degraded:
            degraded[outcome] = degraded.get(outcome, 0) + 1

    known_bytes = 0
    for place, part in _newest_first_images(request.messages):
        if part.source is not None and started is None:
            started = _loop_time()
        if part.source is None and _holds_no_data(part):
            logger.warning(
                "Completion request holds an image with no data",
                role=request.messages[place[0]].role,
            )
            replacements[place] = CompletionTextContentPart(text=_no_data_text())
            record("no_data", is_degraded=True)
            continue
        if part.source is not None and known_bytes >= max_bytes:
            replacements[place] = CompletionTextContentPart(
                text=_over_bytes_text(part.source, max_bytes)
            )
            source_degraded = True
            record("over_bytes", is_degraded=True)
            continue
        if part.source is None:
            known_bytes += _data_length(part)
        candidates.append((place, part))

    # Dedupe the read, not the byte count: a source image shown twice is read once.
    uris = list(dict.fromkeys(part.source for _, part in candidates if part.source is not None))
    resolutions: dict[str, _ResolvedOutcome] = {}
    if uris:
        deadline_at = None if timeout_seconds is None else _loop_time() + timeout_seconds

        def remaining_seconds() -> float | None:
            if deadline_at is None:
                return None
            return max(0.0, deadline_at - _loop_time())

        resolutions = dict(
            zip(
                uris,
                await _resolve_all(uris, session_id, remaining_seconds(), max_concurrent),
                strict=True,
            )
        )
        for retry_index in range(retry_attempts):
            retry_uris = _retryable_uris_within_budget(candidates, resolutions, max_bytes)
            if not retry_uris:
                break
            delay = retry_delay_seconds * (2**retry_index)
            remaining = remaining_seconds()
            if remaining is not None and (remaining <= 0 or delay >= remaining):
                break
            logger.warning(
                "Retrying image source resolution",
                retry_attempt=retry_index + 1,
                retry_count=len(retry_uris),
                delay_seconds=delay,
            )
            await asyncio.sleep(delay)
            remaining = remaining_seconds()
            if remaining is not None and remaining <= 0:
                break
            retried = await _resolve_all(retry_uris, session_id, remaining, max_concurrent)
            resolutions.update(zip(retry_uris, retried, strict=True))

    total = 0
    for place, part in candidates:
        resolved_entry = None if part.source is None else resolutions[part.source]
        resolution = None if resolved_entry is None else resolved_entry.resolution
        shown_part = part if resolution is None else _resolved_part(resolution)
        if isinstance(shown_part, CompletionImageContentPart):
            part_bytes = _data_length(shown_part)
            if part_bytes > 0:
                # Past the byte limit once, every older byte-carrying image is left out too:
                # newest first. A linked image holds no bytes here and stays intact.
                total += part_bytes
                if total > max_bytes:
                    shown_part = CompletionTextContentPart(
                        text=_over_bytes_text(part.source, max_bytes)
                    )
                    if part.source is not None:
                        source_degraded = True
                    record("over_bytes", is_degraded=True)
                elif resolved_entry is not None:
                    record("resolved", is_degraded=False)
        elif resolved_entry is not None:
            source_degraded = True
            record(resolved_entry.outcome, is_degraded=True)
        if shown_part is not part:
            replacements[place] = shown_part

    if (instruments := _instruments()) is not None:
        for outcome, count in outcomes.items():
            instruments.outcomes.add(count, {"outcome": outcome})
        if started is not None:
            status: ImageResolutionStatus = "degraded" if source_degraded else "ok"
            instruments.duration_seconds.record(
                max(_loop_time() - started, 0.0), {"status": status}
            )
    if degraded:
        logger.warning(
            "Completion images degraded to text",
            resolved=outcomes.get("resolved", 0),
            degraded=degraded,
        )
    if not replacements:
        return request
    messages = [
        _with_replaced_parts(message, index, replacements)
        for index, message in enumerate(request.messages)
    ]
    return request.model_copy(update={"messages": messages})


def require_resolved(request: CompletionRequest) -> None:
    """Raise ``UnsupportedCompletionRequestError`` if ``request`` holds an image without data.

    That is an unresolved source image, one with a ``source``, or any other image part whose
    data is empty: a provider would refuse it. The error does not retry, since the same request
    fails the same way.
    """

    for message in request.messages:
        for part in _image_parts(message):
            if part.source is not None:
                raise UnsupportedCompletionRequestError(
                    f"the completion request still holds the source image {part.source}; "
                    "it must be resolved before a provider receives the request"
                )
            if _holds_no_data(part):
                raise UnsupportedCompletionRequestError(
                    "the completion request holds an image with no data"
                )


def _shows_resolved_images(
    message: CompletionMessage,
) -> TypeGuard[CompletionUserMessage | CompletionToolMessage]:
    """Whether ``message`` is one whose source images are resolved: user and tool content.

    Assistant content never holds a source image; ``require_resolved`` refuses one there.
    """

    return isinstance(message, CompletionUserMessage | CompletionToolMessage)


def _image_parts(message: CompletionMessage) -> Iterator[CompletionImageContentPart]:
    if isinstance(message.content, list):
        for part in message.content:
            if isinstance(part, CompletionImageContentPart):
                yield part


type _Place = tuple[int, int]
"""The index of a message in the request, and of a part in its content."""


def _retryable_uris_within_budget(
    candidates: Sequence[tuple[_Place, CompletionImageContentPart]],
    resolutions: Mapping[str, _ResolvedOutcome],
    max_bytes: int,
) -> list[str]:
    """Return deduplicated retryable URIs that could still fit within ``max_bytes``."""

    retryable: list[str] = []
    seen: set[str] = set()
    total = 0
    for _, part in candidates:
        if total >= max_bytes:
            break
        if part.source is None:
            total += _data_length(part)
            continue
        resolution = resolutions[part.source].resolution
        if isinstance(resolution, _EncodedImage):
            total += len(resolution.data_b64)
        elif resolution.retryable and part.source not in seen:
            seen.add(part.source)
            retryable.append(part.source)
    return retryable


def _newest_first_images(
    messages: Sequence[CompletionMessage],
) -> Iterator[tuple[_Place, CompletionImageContentPart]]:
    """Every image part of ``messages``, most recent first, with its place.

    A source image outside user and tool content is left out of the walk, so it stays as it is
    and ``require_resolved`` refuses it.
    """

    for message_index in reversed(range(len(messages))):
        message = messages[message_index]
        if not isinstance(message.content, list):
            continue
        for part_index in reversed(range(len(message.content))):
            part = message.content[part_index]
            if not isinstance(part, CompletionImageContentPart):
                continue
            if part.source is not None and not _shows_resolved_images(message):
                continue
            yield (message_index, part_index), part


def _data_length(part: CompletionImageContentPart) -> int:
    """The base64 data ``part`` holds; a link holds none."""

    data_uri = split_base64_data_uri(part.image_url.url)
    return 0 if data_uri is None else len(data_uri[1])


def _holds_no_data(part: CompletionImageContentPart) -> bool:
    # Read as the providers read it. A URL that is not a data URL is a link, which has no data
    # of its own to hold.
    data_uri = split_base64_data_uri(part.image_url.url)
    return data_uri is not None and not data_uri[1]


async def _resolve_all(
    uris: Sequence[str], session_id: str | None, timeout_seconds: float | None, max_concurrent: int
) -> list[_ResolvedOutcome]:
    if not uris:
        return []
    # A task group, not ``gather``: a timeout or a cancellation of the caller cancels every
    # resolution and waits for it to end, so none keeps running after the completion.
    tasks: list[asyncio.Task[_ResolvedOutcome]] = []
    deadline = asyncio.timeout(timeout_seconds)
    slots = asyncio.Semaphore(max_concurrent)
    try:
        async with deadline, asyncio.TaskGroup() as group:
            tasks = [group.create_task(_resolve(uri, session_id, slots)) for uri in uris]
    except TimeoutError:
        if not deadline.expired():
            raise
        logger.warning(
            "Image source resolution timed out",
            timeout_seconds=timeout_seconds,
            unresolved=sum(task.cancelled() for task in tasks),
        )
    # The task group has ended every task. One the time limit cancelled may be read later.
    return [
        _ResolvedOutcome(
            ImageUnavailable(message=_unavailable_text(uri), retryable=True), "timeout"
        )
        if task.cancelled()
        else task.result()
        for uri, task in zip(uris, tasks, strict=True)
    ]


async def _resolve(uri: str, session_id: str | None, slots: asyncio.Semaphore) -> _ResolvedOutcome:
    # Not ``urlparse``, which raises for a malformed authority of any scheme.
    scheme, separator, _ = uri.partition(":")
    scheme = scheme.lower()
    if not separator or not scheme:
        logger.warning("Image source URI is malformed", uri=uri)
        return _ResolvedOutcome(ImageUnavailable(message=_malformed_text(uri)), "malformed")
    resolver = _RESOLVERS.get(scheme)
    if resolver is None:
        return _ResolvedOutcome(ImageUnavailable(message=_unavailable_text(uri)), "no_resolver")
    parse = IMAGE_REFERENCE_URI_PARSERS.get(scheme)
    try:
        if parse is not None:
            parse(uri)
    except ValueError:
        # The boundary refuses a malformed reference, so only older history can hold one.
        logger.warning("Image source URI is malformed", uri=uri)
        return _ResolvedOutcome(ImageUnavailable(message=_malformed_text(uri)), "malformed")
    async with slots:
        try:
            resolution = await resolver(uri, session_id=session_id)
        except ValueError:
            # A malformed URI: every attempt would fail the same way.
            logger.warning("Image source URI is malformed", uri=uri, exc_info=True)
            return _ResolvedOutcome(ImageUnavailable(message=_malformed_text(uri)), "malformed")
        except Exception:
            # A resolver bug must not fail every later Turn of the Session that holds the image.
            logger.exception("Image source resolver failed", uri=uri)
            return _ResolvedOutcome(
                ImageUnavailable(message=_unavailable_text(uri), retryable=True), "resolver_error"
            )
        if isinstance(resolution, ImageUnavailable):
            outcome: ImageResolutionOutcome = (
                "unavailable_retryable" if resolution.retryable else "unavailable"
            )
            return _ResolvedOutcome(resolution, outcome)
        if not isinstance(resolution, ResolvedImage):
            # Neither answer the protocol names, such as None: a resolver bug, as one that raises.
            logger.error(
                "Image source resolver returned no resolution",
                uri=uri,
                returned=type(resolution).__name__,
            )
            return _ResolvedOutcome(
                ImageUnavailable(message=_unavailable_text(uri), retryable=True), "resolver_error"
            )
        # Core's own rules, off the event loop: decoding and shrinking take a while.
        return await asyncio.to_thread(_normalized, uri, resolution)


def _normalized(uri: str, image: ResolvedImage) -> _ResolvedOutcome:
    """``image`` within the limits Core keeps an inline image to: 1540 px and 5 MiB of base64."""

    if not image.data:
        # Normalization keeps empty bytes as they are, and ``require_resolved`` would then fail
        # the Turn for an image that holds no data.
        logger.error("Image source resolver returned no image data", uri=uri)
        return _ResolvedOutcome(
            ImageUnavailable(message=_unavailable_text(uri)), "normalize_failed"
        )
    try:
        normalized = normalize_image(image.data, image.media_type)
    except BaseException:
        # A Rust panic reaches Python as a BaseException. This runs in a worker thread, so no
        # cancellation is caught here. The same bytes fail the same way, so no attempt retries.
        logger.exception("Image source could not be normalized", uri=uri)
        return _ResolvedOutcome(
            ImageUnavailable(message=_unavailable_text(uri)), "normalize_failed"
        )
    if normalized is None:
        return _ResolvedOutcome(ImageUnavailable(message=_too_large_text(uri)), "normalize_failed")
    normalized_data, media_type = normalized
    return _ResolvedOutcome(
        _EncodedImage(data_b64=base64.b64encode(normalized_data).decode(), media_type=media_type),
        "resolved",
    )


def _resolved_part(
    resolution: _EncodedImage | ImageUnavailable,
) -> CompletionImageContentPart | CompletionTextContentPart:
    match resolution:
        case _EncodedImage():
            url = f"data:{resolution.media_type};base64,{resolution.data_b64}"
            return CompletionImageContentPart(image_url=CompletionImageURL(url=url))
        case ImageUnavailable():
            return CompletionTextContentPart(text=resolution.message)


def _unavailable_text(uri: str) -> str:
    return f"[The image {uri} is unavailable: this session cannot read it.]"


def _too_large_text(uri: str) -> str:
    return f"[The image {uri} is unavailable: it could not be shrunk to 1540 px and 5 MB.]"


def _malformed_text(uri: str) -> str:
    return f"[The image {uri} is unavailable: its address is not valid.]"


def _no_data_text() -> str:
    return "[An image is unavailable: it has no data.]"


def _named(uri: str | None) -> str:
    # An inline image has no name to give: its data URL is the image itself.
    return "An image" if uri is None else f"The image {uri}"


def _over_bytes_text(uri: str | None, max_bytes: int) -> str:
    return (
        f"[{_named(uri)} is not shown: the more recent images of the conversation fill the "
        f"{max_bytes / (1024 * 1024):g} MB of images a request may hold.]"
    )


def _with_replaced_parts(
    message: CompletionMessage,
    message_index: int,
    replacements: Mapping[_Place, CompletionImageContentPart | CompletionTextContentPart],
) -> CompletionMessage:
    if not isinstance(message.content, list) or not any(
        (message_index, part_index) in replacements for part_index in range(len(message.content))
    ):
        return message
    content = [
        replacements.get((message_index, part_index), part)
        for part_index, part in enumerate(message.content)
    ]
    return message.model_copy(update={"content": content})


__all__ = [
    "IMAGE_RESOLUTION_DURATION_METRIC",
    "IMAGE_RESOLUTION_OUTCOMES_METRIC",
    "IMAGE_SOURCE_RETRY_DELAY_SECONDS",
    "ImageResolutionOutcome",
    "ImageResolutionStatus",
    "ImageSourceResolution",
    "ImageSourceResolver",
    "ImageUnavailable",
    "ResolvedImage",
    "register_image_source_resolver",
    "require_resolved",
    "resolve_image_sources",
]
