"""Recognize a model provider's refusal of the images a request holds.

`classify_image_refusal` reads a failed reply's HTTP status and body, and returns an
`ImageRefusal` for every 400, 413 or 422: its `kind` names the refusal when the provider's
text is one this module knows, and is `unrecognized` otherwise. The logs read it
(`image_refusal_telemetry`). The Mistral provider also takes the limit of the Mistral API's own
`count` refusal from it, and lowers the Session's image limit to that limit. No other kind
changes the Runtime's behavior.

Each known text is matched whole, as its producer writes it:

- the Mistral API refuses more images than the route takes with the type
  `invalid_request_invalid_args` and "Total number of images exceeds the maximum allowed of
  {limit}.", an image over its byte limit with the type `invalid_request_file` and "File
  '{file}' is too large. Maximum allowed size is {size}.", any other image it cannot load
  with the type `invalid_request_file`, and a model without image input with "Image input is
  not enabled for this model";
- Anthropic refuses more images than it takes with "too many images and documents: {images}
  + {documents} > {limit}", an image over its byte limit with "image exceeds {n} MB maximum:
  {size} bytes > {limit} bytes", and an image over its side limit with "At least one of the
  image dimensions exceed max allowed size: {limit} pixels" (or "... for many-image
  requests: ...") and the details `image_dimensions_too_large`;
- an endpoint that takes no image in a message with role `tool` refuses it with one of the
  texts `tool_message_images` knows, such as OpenAI's "Image URLs are only allowed for
  messages with role 'user', but this message with role 'tool' contains an image URL.";
- a LiteLLM proxy puts the upstream provider's error in its own message, as
  "litellm.{Error}: {Upstream}Exception - {upstream body}", which is read in turn.

An HTTP 400 in the shape of either count refusal whose limit cannot be read is
`count_unparsed`: the Mistral API's type `invalid_request_invalid_args` or code `3051` with a
message that starts "Total number of images exceeds the maximum allowed", or a message that
starts "too many images and documents". The same Mistral sentence for "audio items" or
"documents" is not one.

A provider message can quote the request, such as the start of an image's base64 data:
`scrub_provider_text` removes data URIs, opaque runs and URL paths before a message is kept.
"""

import ast
import json
import re
from typing import Literal

from ..http import shown_origin
from ..model import RuntimeModel
from .tool_message_images import refuses_tool_message_images

type ImageRefusalKind = Literal[
    # More images than the route takes.
    "count",
    # A 400 in the shape of a count refusal, whose limit cannot be read.
    "count_unparsed",
    # One image over the provider's byte limit.
    "image_bytes",
    # One image with a side over the provider's pixel limit.
    "image_pixels",
    # An image the provider could not load, such as data that is not an image.
    "image_unreadable",
    # A model that takes no image input.
    "image_unsupported",
    # An endpoint that takes no image in a message with role `tool`.
    "tool_message_image",
    # A 400, 413 or 422 whose text is not one of the above.
    "unrecognized",
]
type ImageRefusalUnit = Literal["images", "bytes", "pixels"]


class ImageRefusal(RuntimeModel):
    """What a provider's 400, 413 or 422 says about the images of the request it refused."""

    kind: ImageRefusalKind
    http_status: int
    route_origin: str | None = None
    """The scheme, host and port the request went to; never its path or query."""
    upstream: str | None = None
    """The provider behind a LiteLLM proxy, in lower case, such as `mistral` or `azure_ai`."""
    provider_error_type: str | None = None
    provider_error_code: str | None = None
    limit: int | None = None
    """The limit the provider names, in `limit_unit`."""
    limit_unit: ImageRefusalUnit | None = None
    refused_value: int | None = None
    """The value the provider names as over `limit`, when it names one."""
    provider_message: str | None = None
    """The provider's own message, scrubbed, for an `unrecognized` or `count_unparsed` refusal
    only."""


_REFUSAL_STATUSES = frozenset({400, 413, 422})
# Error bodies are small; a larger one is read as text, never parsed.
_MAX_BODY_CHARS = 64 * 1024
# A LiteLLM proxy can sit behind another one.
_MAX_UNWRAPS = 2
_FIELD_MAX_CHARS = 64
PROVIDER_MESSAGE_MAX_CHARS = 200

_LITELLM_WRAPPER = re.compile(r"litellm\.[A-Za-z]+Error: (\w+?)Exception - ")
# LiteLLM ends its message with a sentence of its own after the upstream body.
_LITELLM_TRAILER = "\n\nLiteLLM: "

_INVALID_ARGS_TYPE = "invalid_request_invalid_args"
_INVALID_FILE_TYPE = "invalid_request_file"
# `INVALID_REQUEST_INVALID_ARGS`, the Mistral API's code for the type above.
_INVALID_ARGS_NUMBER = "3051"
# The Mistral API writes the same sentence for audio items and documents, with their label.
_MISTRAL_TOO_MANY_IMAGES = re.compile(
    r"Total number of images exceeds the maximum allowed of (\d{1,10})\."
)
_MISTRAL_FILE_TOO_LARGE = re.compile(
    # Older deployments add " bytes" after the size.
    r"File '.*' is too large\. Maximum allowed size is (\d{1,6}(?:\.\d)?) (B|kB|MB|GB|TB)"
    r"(?: bytes)?\.",
    re.DOTALL,
)
# The Mistral API writes sizes in powers of 1,024, with one decimal.
_MISTRAL_SIZE_UNITS = {"B": 1, "kB": 1024, "MB": 1024**2, "GB": 1024**3, "TB": 1024**4}
_MISTRAL_IMAGE_INPUT_DISABLED = "Image input is not enabled for this model"
_ANTHROPIC_TOO_MANY_IMAGES = re.compile(
    r"too many images and documents: (\d{1,10}) \+ (\d{1,10}) > (\d{1,10})"
)
# The start of each count refusal, which names images whatever follows it.
_MISTRAL_TOO_MANY_IMAGES_START = "Total number of images exceeds the maximum allowed"
_ANTHROPIC_TOO_MANY_IMAGES_START = "too many images and documents"
# Anthropic starts its message with the path of the refused block.
_ANTHROPIC_IMAGE_BYTES = re.compile(
    r"(?:\S+: )?image exceeds \d{1,6} MB maximum: (\d{1,15}) bytes > (\d{1,15}) bytes"
)
_ANTHROPIC_IMAGE_PIXELS = re.compile(
    r"(?:\S+: )?At least one of the image dimensions exceed max allowed size"
    r"(?: for many-image requests)?: (\d{1,7}) pixels"
)
# Anthropic's `details.error_code` for an image side over its limit.
_ANTHROPIC_SIDE_TOO_LARGE = "image_dimensions_too_large"


def classify_image_refusal(
    status: int | None, body: str | None, *, route_origin: str | None = None
) -> ImageRefusal | None:
    """Describe a failed reply's refusal; `None` unless its status is 400, 413 or 422."""

    if status not in _REFUSAL_STATUSES:
        return None
    error = _read_error(body or "")
    refusal = ImageRefusal(
        kind="unrecognized",
        http_status=status,
        route_origin=route_origin,
        upstream=error.upstream,
        provider_error_type=_short(error.type),
        provider_error_code=_short(error.code),
    )
    known = _known_refusal(error)
    if known is not None:
        return refusal.model_copy(update=known)
    if status == 400 and _is_unparsed_count(error):
        message = scrub_provider_text(error.message or "")
        return refusal.model_copy(
            update={"kind": "count_unparsed", "limit_unit": "images", "provider_message": message}
        )
    text = error.message if error.message is not None else _plain_text(body)
    message = None if text is None else scrub_provider_text(text)
    return refusal.model_copy(update={"provider_message": message or None})


def scrub_provider_text(text: str, *, max_chars: int = PROVIDER_MESSAGE_MAX_CHARS) -> str:
    """Return `text` on one line without data URIs, opaque runs or URL paths, cut to `max_chars`.

    A data URI becomes `data:<redacted>`, a URL its origin, and a run of 32 or more base64 or
    token characters `<redacted:N>`, N being its length: such a run can be image data or a key.
    The text is cut after it is scrubbed, so a cut never leaves part of a run behind.
    """

    text = text[:_MAX_BODY_CHARS]
    text = _DATA_URI.sub("data:<redacted>", text)
    text = _URL.sub(lambda match: shown_origin(match.group()), text)
    text = _OPAQUE_RUN.sub(lambda match: f"<redacted:{len(match.group())}>", text)
    text = " ".join(text.split())
    if len(text) > max_chars:
        return text[: max_chars - 3] + "..."
    return text


_DATA_URI = re.compile(r"data:[^\s'\"]*")
_URL = re.compile(r"https?://[^\s'\"<>]+")
_OPAQUE_RUN = re.compile(r"[A-Za-z0-9+/=_-]{32,}")


class _ProviderError:
    """The fields of a provider's error body, after any LiteLLM wrapper."""

    def __init__(self) -> None:
        self.message: str | None = None
        self.type: str | None = None
        self.code: str | None = None
        self.details: dict[str, object] = {}
        self.upstream: str | None = None

    def read(self, payload: dict[str, object]) -> None:
        """Read the fields of one JSON error body: top level, or under `error`."""
        error = payload.get("error")
        source: dict[str, object] = error if isinstance(error, dict) else payload  # pyright: ignore[reportUnknownVariableType]
        message = source.get("message")
        if not isinstance(message, str) and isinstance(error, str):
            message = error
        self.message = message.strip() if isinstance(message, str) else None
        self.type = _text(source.get("type"))
        self.code = _text(source.get("code"))
        details = source.get("details")
        self.details = details if isinstance(details, dict) else {}  # pyright: ignore[reportUnknownMemberType]


def _read_error(body: str) -> _ProviderError:
    error = _ProviderError()
    payload = _leading_json_object(body)
    if payload is None:
        return error
    error.read(payload)
    for _ in range(_MAX_UNWRAPS):
        if error.message is None:
            break
        wrapper = _LITELLM_WRAPPER.match(error.message)
        if wrapper is None:
            break
        error.upstream = wrapper.group(1).lower()
        inner = error.message[wrapper.end() :]
        inner_payload = _leading_json_object(inner)
        if inner_payload is None:
            error.message = inner.split(_LITELLM_TRAILER, 1)[0].strip() or None
            break
        error.read(inner_payload)
    return error


def _known_refusal(error: _ProviderError) -> dict[str, object] | None:
    """The fields of a refusal whose text this module knows, else `None`."""

    message = error.message
    if message is None:
        return None
    if refuses_tool_message_images(message):
        return {"kind": "tool_message_image"}
    if error.type == _INVALID_ARGS_TYPE:
        if match := _MISTRAL_TOO_MANY_IMAGES.fullmatch(message):
            return _fields("count", "images", limit=int(match.group(1)))
        if message == _MISTRAL_IMAGE_INPUT_DISABLED:
            return {"kind": "image_unsupported"}
    if match := _ANTHROPIC_TOO_MANY_IMAGES.fullmatch(message):
        images, documents, limit = (int(group) for group in match.groups())
        return _fields("count", "images", limit=limit, refused=images + documents)
    if error.type == _INVALID_FILE_TYPE:
        if match := _MISTRAL_FILE_TOO_LARGE.fullmatch(message):
            size = float(match.group(1)) * _MISTRAL_SIZE_UNITS[match.group(2)]
            return _fields("image_bytes", "bytes", limit=round(size))
        return {"kind": "image_unreadable"}
    if match := _ANTHROPIC_IMAGE_BYTES.fullmatch(message):
        return _fields(
            "image_bytes", "bytes", limit=int(match.group(2)), refused=int(match.group(1))
        )
    pixels = _ANTHROPIC_IMAGE_PIXELS.fullmatch(message)
    if pixels is not None or error.details.get("error_code") == _ANTHROPIC_SIDE_TOO_LARGE:
        limit = error.details.get("max_side_length_pixels")
        if not isinstance(limit, int) or isinstance(limit, bool):
            limit = int(pixels.group(1)) if pixels is not None else None
        return _fields("image_pixels", "pixels", limit=limit)
    return None


def _is_unparsed_count(error: _ProviderError) -> bool:
    """Whether a refusal that `_known_refusal` did not read starts as a count refusal does."""

    message = error.message
    if message is None:
        return False
    mistral_shape = error.type == _INVALID_ARGS_TYPE or error.code == _INVALID_ARGS_NUMBER
    if mistral_shape and message.startswith(_MISTRAL_TOO_MANY_IMAGES_START):
        return True
    return message.startswith(_ANTHROPIC_TOO_MANY_IMAGES_START)


def _fields(
    kind: ImageRefusalKind,
    unit: ImageRefusalUnit,
    *,
    limit: int | None,
    refused: int | None = None,
) -> dict[str, object]:
    return {"kind": kind, "limit": limit, "limit_unit": unit, "refused_value": refused}


def _leading_json_object(text: str) -> dict[str, object] | None:
    """The JSON object `text` starts with, also as a Python bytes literal, else `None`.

    Text after the object, such as LiteLLM's own sentence, is ignored.
    """

    text = text.strip()
    if len(text) > _MAX_BODY_CHARS:
        return None
    if text.startswith(("b'", 'b"')):
        decoded = _bytes_literal(text)
        if decoded is None:
            return None
        text = decoded.strip()
    try:
        payload, _ = json.JSONDecoder().raw_decode(text)
    except (ValueError, RecursionError):
        return None
    return payload if isinstance(payload, dict) else None  # pyright: ignore[reportUnknownVariableType]


def _bytes_literal(text: str) -> str | None:
    """Decode the Python bytes literal `text` starts with, such as `b'{...}'`."""

    quote = text[1]
    index = 2
    while index < len(text):
        char = text[index]
        if char == "\\":
            index += 2
            continue
        if char == quote:
            try:
                value = ast.literal_eval(text[: index + 1])
            except (ValueError, SyntaxError, MemoryError, RecursionError):
                return None
            return value.decode("utf-8", "replace") if isinstance(value, bytes) else None
        index += 1
    return None


def _plain_text(body: str | None) -> str | None:
    """A body that is not JSON, as text; an HTML page comes from a proxy and says nothing."""

    if body is None or not (text := body.strip()) or text.startswith(("<", "{", "[")):
        return None
    return text


def _text(value: object) -> str | None:
    if isinstance(value, bool) or not isinstance(value, str | int):
        return None
    return str(value)


def _short(value: str | None) -> str | None:
    return None if value is None else scrub_provider_text(value, max_chars=_FIELD_MAX_CHARS)


__all__ = [
    "PROVIDER_MESSAGE_MAX_CHARS",
    "ImageRefusal",
    "ImageRefusalKind",
    "ImageRefusalUnit",
    "classify_image_refusal",
    "scrub_provider_text",
]
