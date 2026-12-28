"""The log line and counter of a model provider's refusal of a request's images.

`report_image_refusal` runs once per model call, after the call failed, with the request the
provider received. It logs `completion_image_refusal` at WARNING and adds one to the counter
`IMAGE_REFUSALS_METRIC` for each refusal that `image_refusal` recognized, and for each
`unrecognized` 400, 413 or 422 of a request that held an image: that is how a new refusal text
is found. A host's ambient log ids (Session, Turn, Action) go on the line.

The line never carries the request, its images or a header: only counts, sizes, the provider's
error type and code, and for an `unrecognized` or `count_unparsed` refusal its message,
scrubbed and cut to 200 characters. Nothing here changes what the call returns.
"""

from dataclasses import dataclass
from functools import cache
from typing import TYPE_CHECKING

# Imported at module level so the module is also safe in a sandboxed workflow;
# production Harness workflows run unsandboxed (enforce_determinism=False).
try:
    from opentelemetry import metrics as _otel_metrics
except ImportError:  # OpenTelemetry is optional.
    _otel_metrics = None

from ..logging import get_logger, replaying
from .image_refusal import ImageRefusal
from .models import (
    CompletionExecutionFailed,
    CompletionExecutionResult,
    CompletionImageContentPart,
    CompletionRequest,
)
from .providers.utils import split_base64_data_uri

if TYPE_CHECKING:
    from opentelemetry.metrics import Counter

logger = get_logger(__name__)

_METER_NAME = "mistralai.vibe.harness"
IMAGE_REFUSALS_METRIC = "agents_platform.agent_runtime.completion.image_refusals"
IMAGE_REFUSAL_EVENT = "completion_image_refusal"


@dataclass(frozen=True, slots=True)
class RequestImages:
    """The images of one model request, measured without decoding them."""

    sent: int = 0
    """Image parts in the request."""
    remote: int = 0
    """Images sent as a URL for the provider to fetch, not as data."""
    bytes_total: int = 0
    """Characters of base64 data in the request's data URIs: what providers measure."""
    bytes_max: int = 0
    """Characters of base64 data in its largest data URI."""


def request_images(request: CompletionRequest) -> RequestImages:
    """Count and measure the images `request` holds."""

    sent = remote = total = largest = 0
    for message in request.messages:
        if isinstance(message.content, str):
            continue
        for part in message.content:
            if not isinstance(part, CompletionImageContentPart):
                continue
            sent += 1
            data_uri = split_base64_data_uri(part.image_url.url)
            if data_uri is None:
                remote += 1
                continue
            size = len(data_uri[1])
            total += size
            largest = max(largest, size)
    return RequestImages(sent=sent, remote=remote, bytes_total=total, bytes_max=largest)


def report_image_refusal(
    outcome: CompletionExecutionResult,
    request: CompletionRequest,
    *,
    provider: str,
    model: str,
) -> None:
    """Log and count the refusal of `request`'s images that `outcome` reports, if any."""

    if not isinstance(outcome, CompletionExecutionFailed):
        return
    refusal = outcome.failure.image_refusal
    if refusal is None:
        return
    images = request_images(request)
    # Another 4xx without an image, or one the Runtime already reads otherwise (a prompt
    # over the context window, a refused output format), says nothing about images.
    if refusal.kind == "unrecognized" and (images.sent == 0 or outcome.failure.kind != "provider"):
        return
    _count(refusal, provider=provider)
    logger.warning(
        IMAGE_REFUSAL_EVENT,
        error_type="image_refusal",
        provider=provider,
        model=model,
        purpose=request.purpose,
        route_origin=refusal.route_origin,
        upstream=refusal.upstream,
        refusal_kind=refusal.kind,
        refusal_limit=refusal.limit,
        refusal_limit_unit=refusal.limit_unit,
        refused_value=refusal.refused_value,
        http_status=refusal.http_status,
        provider_error_type=refusal.provider_error_type,
        provider_error_code=refusal.provider_error_code,
        provider_message=refusal.provider_message,
        images_sent=images.sent,
        images_remote=images.remote,
        image_bytes_total=images.bytes_total,
        image_bytes_max=images.bytes_max,
    )


@cache
def _counter() -> "Counter | None":
    if _otel_metrics is None:
        return None
    return _otel_metrics.get_meter(_METER_NAME).create_counter(
        IMAGE_REFUSALS_METRIC,
        unit="{refusal}",
        description=(
            "Model requests a provider refused for their images, by completion provider type, "
            "refusal kind (count, count_unparsed, image_bytes, image_pixels, image_unreadable, "
            "image_unsupported, tool_message_image, unrecognized) and the upstream provider "
            "behind a LiteLLM proxy (none without one). An unrecognized refusal counts only "
            "when the request held an image."
        ),
    )


def _count(refusal: ImageRefusal, *, provider: str) -> None:
    if replaying() or (counter := _counter()) is None:
        return
    counter.add(
        1,
        {
            "provider": provider,
            "refusal_kind": refusal.kind,
            "upstream": refusal.upstream or "none",
        },
    )


__all__ = [
    "IMAGE_REFUSALS_METRIC",
    "IMAGE_REFUSAL_EVENT",
    "RequestImages",
    "report_image_refusal",
    "request_images",
]
