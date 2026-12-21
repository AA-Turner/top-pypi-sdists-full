"""Source images: images whose bytes the platform holds, named by a URI.

A source image is a standard MCP image block with empty ``data`` and its URI under the
``_meta`` key ``IMAGE_SOURCE_META_KEY``::

    {"type": "image", "data": "", "mimeType": "image/png",
     "_meta": {"ai.mistral.agents/source":
               {"version": 1, "type": "uri", "uri": "upload://agents/<id>"}}}

The source value is versioned. ``version`` is required, an integer, and one of
``IMAGE_SOURCE_VERSIONS``. A version 1 value holds a ``type`` string that says how it names the
bytes; version 1 knows one type, ``IMAGE_SOURCE_TYPE_URI`` (``"uri"``), whose value holds a
non-blank ``uri`` string, whose scheme picks the resolver. A missing, non-string or unknown
``type`` is refused like an unknown ``version``. Readers ignore other fields of a known version,
and writers emit only ``version``, ``type`` and ``uri``: a change readers must understand bumps
``version``, and another way to name the bytes, such as an id, is a new ``type``. Core applies
the same rules, and both check them against one case table
(``harness/fixtures/image_source_cases.json``).

Core stores it as it is, so history, checkpoints and Workflow payloads never hold the bytes; the
Runtime puts them in before each completion. A Session shows it as an ``image`` block whose
``uri`` is that URI, an *image reference* such as ``upload://agents/<id>``: a client never sees
the empty ``data`` or the ``_meta`` key.

Only a trusted caller names the image reference schemes it accepts, per call
(``to_core_content(blocks, image_reference_schemes=...)``): the Agents SDK's own resource tools,
for their results. Every other caller, a client's message, a local Session, an agent's own tools
and Hooks, client tool and sign-in answers and v1 history included, passes none, and refuses such
an image as it refuses any URI that is neither an HTTP(S) URL nor a base64 image data URI.

A *web image* is a source image whose URI is an HTTP(S) URL: what any caller's ``image`` block
with such a URL becomes, so history keeps it an image and a resource link stays a link. No
resolver reads its bytes: a model that reads images gets its link (``content.web_image_link``),
and one without image input its ``[Image]`` text, until web images are fetched when they enter
history (ADR 0045). It names no bytes the platform holds, so a
Hook may hand one back that it was not shown.

The ``ai.mistral.agents/`` and ``mistralai.vibe.harness/`` ``_meta`` namespaces belong to the
Runtime: every ingress strips the source key from content it did not produce
(``strip_image_sources``).
"""

import re
from collections.abc import Callable, Collection, Mapping, Sequence
from types import MappingProxyType
from typing import Final
from urllib.parse import quote

from pydantic import HttpUrl, JsonValue, TypeAdapter, ValidationError

from ..app_server.session.models import content as session_content
from ..app_server.session.upload_uris import UPLOAD_URI_SCHEME, parse_upload_reference
from ..core import protocol as core_protocol
from .meta_keys import AGENTS_META_KEY_PREFIX

IMAGE_SOURCE_META_KEY: Final = f"{AGENTS_META_KEY_PREFIX}source"
"""The ``_meta`` key of a source image: ``{"version": 1, "type": "uri", "uri": <its URI>}``."""

IMAGE_SOURCE_VERSION: Final = 1
"""The source value version this Runtime writes."""

IMAGE_SOURCE_VERSIONS: Final = frozenset({IMAGE_SOURCE_VERSION})
"""The source value versions this Runtime reads."""

IMAGE_SOURCE_TYPE_URI: Final = "uri"
"""The source value type that names the bytes by its ``uri``, the only type version 1 knows."""

IMAGE_REFERENCE_URI_PARSERS: Final[Mapping[str, Callable[[str], object]]] = MappingProxyType(
    {UPLOAD_URI_SCHEME: parse_upload_reference}
)
"""The image reference schemes, each with the parser that checks a URI's shape.

A parser raises ``ValueError`` for a malformed URI of its scheme.
"""

MODEL_IMAGE_MEDIA_TYPES: Final = frozenset({"image/png", "image/jpeg", "image/gif", "image/webp"})
"""The image media types every image model reads, as ``model_image_media_type`` names them."""

_MEDIA_TYPE_ALIASES: Final = MappingProxyType({"image/jpg": "image/jpeg"})

_WEB_IMAGE_SCHEMES: Final = frozenset({"http", "https"})
_HTTP_URL_ADAPTER: Final = TypeAdapter(HttpUrl)
_HTTP_URL_SAFE_CHARACTERS: Final = ":/?#[]@!$&'()*+,;=%"
_INVALID_PERCENT_ESCAPE_PATTERN: Final = re.compile(r"%(?![0-9A-Fa-f]{2})")
# What a URL parser skips before the scheme: the C0 controls and the space.
_C0_CONTROL_OR_SPACE: Final = "".join(map(chr, range(0x21)))


def model_image_media_type(media_type: str | None) -> str | None:
    """``media_type`` as one of ``MODEL_IMAGE_MEDIA_TYPES``, else ``None``.

    Case and parameters are ignored, and an alias reads as its usual name: ``image/jpg`` is
    ``image/jpeg``.
    """

    if media_type is None:
        return None
    essence = media_type.partition(";")[0].strip().lower()
    essence = _MEDIA_TYPE_ALIASES.get(essence, essence)
    return essence if essence in MODEL_IMAGE_MEDIA_TYPES else None


def image_reference_scheme(uri: str) -> str | None:
    """The image reference scheme of ``uri``, such as ``upload``, accepted or not; else ``None``."""

    # Not ``urlparse``, which raises for a malformed authority of any scheme.
    scheme, separator, _ = uri.partition(":")
    scheme = scheme.lower()
    return scheme if separator and scheme in IMAGE_REFERENCE_URI_PARSERS else None


def is_image_reference_uri(uri: str, schemes: Collection[str]) -> bool:
    """Whether ``uri`` is an image reference whose scheme is one of ``schemes``.

    ``schemes`` are the image reference schemes the caller accepts, such as ``{"upload"}``. The
    URI's shape is not checked: ``check_image_reference`` does.
    """

    scheme = image_reference_scheme(uri)
    return scheme is not None and scheme in {accepted.lower() for accepted in schemes}


def check_image_reference(uri: str, media_type: str | None) -> str:
    """Check the shape and media type of the image reference ``uri``; return its media type.

    The media type is ``media_type`` as ``model_image_media_type`` names it. Whether the caller
    accepts the reference's scheme is the caller's check (``is_image_reference_uri``).

    Raises:
        ValueError: The URI is not an image reference, does not have its scheme's shape, or
            ``media_type`` is not an image type every model reads.
    """

    scheme = image_reference_scheme(uri)
    if scheme is None:
        raise ValueError("the image's URI is not an image reference")
    try:
        IMAGE_REFERENCE_URI_PARSERS[scheme](uri)
    except ValueError as error:
        # The parser's words quote the URI, which can be long: the refusal names the shape only.
        raise ValueError(
            f"the image's {scheme}: URI is malformed: send it as the upload returned it, "
            "such as upload://agents/<id>"
        ) from error
    resolved = model_image_media_type(media_type)
    if resolved is None:
        raise ValueError(
            "an image that references an upload needs its media type, one of "
            f"{', '.join(sorted(MODEL_IMAGE_MEDIA_TYPES))}"
        )
    return resolved


def image_source_uri(block: core_protocol.ImageContentBlock) -> str | None:
    """The URI of the Core image ``block`` if it is a valid source image, else ``None``.

    It is one when its ``data`` is empty and its source key holds an object whose ``version`` is
    an integer in ``IMAGE_SOURCE_VERSIONS``, whose ``type`` is ``IMAGE_SOURCE_TYPE_URI`` and whose
    ``uri`` is a non-blank string. Other fields are ignored.
    """

    if block.data:
        return None
    source = (block.meta or {}).get(IMAGE_SOURCE_META_KEY)
    if not isinstance(source, Mapping):
        return None
    version = source.get("version")
    # ``bool`` is an ``int`` in Python, and ``1.0`` equals ``1``: neither is an integer in JSON.
    if type(version) is not int or version not in IMAGE_SOURCE_VERSIONS:
        return None
    if source.get("type") != IMAGE_SOURCE_TYPE_URI:
        return None
    uri = source.get("uri")
    return uri if isinstance(uri, str) and uri.strip() else None


def has_web_scheme(uri: str) -> bool:
    """Whether ``uri``'s scheme is ``http`` or ``https``, in any case.

    C0 controls and spaces before the scheme are skipped, as a URL parser skips them.
    """

    # Not ``urlparse``, which raises for a malformed authority of any scheme.
    scheme, separator, _ = uri.lstrip(_C0_CONTROL_OR_SPACE).partition(":")
    return bool(separator) and scheme.lower() in _WEB_IMAGE_SCHEMES


def check_web_image_url(uri: str) -> str:
    """``uri`` without surrounding spaces, if a web image may name it, else ``ValueError``.

    It must be a valid HTTP(S) URL that needs no escaping. The refusal texts are fixed: none
    quotes the URL.
    """

    if not has_web_scheme(uri):
        raise ValueError("images must use an HTTP(S) URL or a base64 image data URI")
    uri = uri.strip()
    if quote(uri, safe=_HTTP_URL_SAFE_CHARACTERS) != uri or _INVALID_PERCENT_ESCAPE_PATTERN.search(
        uri
    ):
        raise ValueError("image URLs must not require escaping")
    try:
        _HTTP_URL_ADAPTER.validate_python(uri)
    except ValidationError as error:
        raise ValueError("images must use a valid HTTP URL") from error
    return uri


def web_image_uri(block: core_protocol.ImageContentBlock) -> str | None:
    """The URL of the Core image ``block`` if it is a web image, else ``None``.

    A web image is a valid source image whose URI is a URL ``check_web_image_url`` accepts, as
    the Session mapping made it: a Hook cannot make one of another URI.
    """

    uri = image_source_uri(block)
    if uri is None:
        return None
    try:
        return uri if check_web_image_url(uri) == uri else None
    except ValueError:
        return None


def image_reference(
    uri: str, media_type: str, *, alt_text: str | None = None
) -> session_content.ImageContentBlock:
    """The Session image that shows the model the image the reference ``uri`` names.

    Raises ``ValueError`` when ``uri`` is not a well-formed image reference or ``media_type`` is
    not an image type every model reads. A Turn reads it only from a trusted caller that passes its
    scheme, such as the Agents SDK's own resource tools.
    """

    resolved = check_image_reference(uri, media_type)
    return session_content.ImageContentBlock(uri=uri, media_type=resolved, alt_text=alt_text)


def core_source_image(
    uri: str, mime_type: str, *, meta: Mapping[str, JsonValue] | None = None
) -> core_protocol.ImageContentBlock:
    """The Core image that names ``uri`` instead of holding bytes, with ``meta``'s other keys."""

    if not uri.strip():
        raise ValueError("a source image's uri must not be blank")
    return core_protocol.ImageContentBlock.model_validate(
        {
            "data": "",
            "mimeType": mime_type,
            "_meta": {
                **(meta or {}),
                IMAGE_SOURCE_META_KEY: {
                    "version": IMAGE_SOURCE_VERSION,
                    "type": IMAGE_SOURCE_TYPE_URI,
                    "uri": uri,
                },
            },
        }
    )


def strip_image_sources[BlockT](blocks: Sequence[BlockT]) -> list[BlockT]:
    """``blocks`` without the source key in any image's ``_meta``; other keys stay.

    Every ingress of content the Runtime did not produce applies it, so only the Runtime's own
    producers name a source image. An image left with empty ``data`` then holds no image: the
    caller refuses it.
    """

    return [_without_source(block) for block in blocks]


def _without_source[BlockT](block: BlockT) -> BlockT:
    if not isinstance(block, core_protocol.ImageContentBlock | session_content.ImageContentBlock):
        return block
    meta = block.meta
    if meta is None or IMAGE_SOURCE_META_KEY not in meta:
        return block
    rest = {key: value for key, value in meta.items() if key != IMAGE_SOURCE_META_KEY}
    return block.model_copy(update={"meta": rest or None})


__all__ = [
    "IMAGE_REFERENCE_URI_PARSERS",
    "IMAGE_SOURCE_META_KEY",
    "IMAGE_SOURCE_TYPE_URI",
    "IMAGE_SOURCE_VERSION",
    "IMAGE_SOURCE_VERSIONS",
    "MODEL_IMAGE_MEDIA_TYPES",
    "check_image_reference",
    "core_source_image",
    "image_reference",
    "image_reference_scheme",
    "image_source_uri",
    "is_image_reference_uri",
    "model_image_media_type",
    "strip_image_sources",
]
