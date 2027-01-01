"""Ordered text and image parts for cross-protocol request conversion."""

import base64
import re
from urllib.parse import urlsplit

from pydantic import AnyHttpUrl, TypeAdapter

from model_proxy.types.endpoint import ModelEndpoint


_HTTP_URL = TypeAdapter(AnyHttpUrl)


def remote_url(value: object) -> str:
    """Validate the URL without reserializing signed paths or query strings."""
    if not isinstance(value, str):
        raise ValueError("Expected an HTTP(S) image URL.")
    if not value.isprintable() or " " in value or "\\" in value or re.search(r"%(?![0-9a-fA-F]{2})", value):
        raise ValueError("Invalid character or escape in image URL.")
    try:
        parts = urlsplit(value)
        # Check only the origin. CDN paths and signed query strings may contain raw [] or |.
        if not parts.hostname or "@" in parts.netloc or parts.netloc.endswith(":") or parts.port == 0:
            raise ValueError
        origin = _HTTP_URL.validate_python(f"{parts.scheme}://{parts.netloc}", strict=True)
        if not origin.host or '"' in origin.host:
            raise ValueError
        origin.host.encode("idna")  # Reject empty or oversized labels without rewriting the address.
    except ValueError:
        # URL parser errors can include credentials and signed query parameters.
        raise ValueError("Invalid HTTP(S) image URL.") from None
    return value


def validate_image_data(media_type: object, data: str) -> None:
    if media_type not in ("image/jpeg", "image/png", "image/gif", "image/webp"):
        raise ValueError("Only JPEG, PNG, GIF, and WebP images are supported.")
    if not data or not base64.b64decode(data, validate=True):
        raise ValueError("Expected nonempty base64 image data.")


def _image_source(url: object) -> dict:
    if isinstance(url, str) and url.startswith("data:"):
        header, _, data = url.partition(";base64,")
        media_type = header[5:]
        validate_image_data(media_type, data)
        return {"type": "base64", "media_type": media_type, "data": data}
    return {"type": "url", "url": remote_url(url)}


def _image_keys(value: dict, allowed: set[str], path: str) -> None:
    for key in value:
        if key not in allowed:
            # Do not echo arbitrary client-supplied keys or values in diagnostics.
            field = f"{path}.{key}" if key in ("file_id", "detail", "url", "image_url") else path
            raise ValueError(f"{field}: unsupported image field.")


def _image(part: dict, target: ModelEndpoint, path: str) -> dict:
    image = part.get("image_url")
    if part["type"] == "image_url":
        _image_keys(part, {"type", "image_url"}, path)
        path += ".image_url"
        if not isinstance(image, dict):
            raise ValueError(f"{path}: expected a Chat image_url object.")
        _image_keys(image, {"url", "detail"}, path)
        url_path = f"{path}.url"
        url, options = image.get("url"), image
    else:
        _image_keys(part, {"type", "image_url", "detail"}, path)
        url_path = f"{path}.image_url"
        url, options = image, part

    detail = options.get("detail", "auto")
    if detail not in ("auto", "low", "high"):
        raise ValueError(f"{path}.detail: unsupported image detail.")
    try:
        source = _image_source(url)
    except ValueError as exc:
        raise ValueError(f"{url_path}: {exc}") from exc
    if target == ModelEndpoint.MESSAGES:
        if detail != "auto":
            raise ValueError(f"{path}.detail: Messages cannot preserve explicit image detail.")
        return {"type": "image", "source": source}
    if target == ModelEndpoint.RESPONSES:
        return {"type": "input_image", "image_url": url, "detail": detail}
    chat_image = {"url": url}
    if "detail" in options:
        chat_image["detail"] = detail
    return {"type": "image_url", "image_url": chat_image}


def from_openai(value: object, role: str, source: ModelEndpoint, target: ModelEndpoint, path: str) -> str | list[dict]:
    if isinstance(value, str):
        return value
    if not isinstance(value, list):
        raise ValueError("Expected a string or an array of content parts.")
    chat = source == ModelEndpoint.CHAT_COMPLETIONS
    text_kind = "text" if chat else ("output_text" if role == "assistant" else "input_text")
    image_kind = "image_url" if chat else "input_image"
    target_text = "input_text" if target == ModelEndpoint.RESPONSES else "text"
    parts = []
    for index, part in enumerate(value):
        if not isinstance(part, dict):
            raise ValueError("Expected a content part object.")
        if part.get("type") == text_kind and set(part) == {"type", "text"} and isinstance(part["text"], str):
            parts.append({"type": target_text, "text": part["text"]})
        elif part.get("type") == image_kind and role in ("user", "tool"):
            parts.append(_image(part, target, f"{path}[{index}]"))
        else:
            raise ValueError(f"{path}[{index}]: unsupported content part for this role.")
    if all(part["type"] == target_text for part in parts):
        return "".join(part["text"] for part in parts)
    return parts
