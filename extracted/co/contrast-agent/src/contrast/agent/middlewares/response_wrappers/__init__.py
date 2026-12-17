# Copyright © 2026 Contrast Security, Inc.
# See https://www.contrastsecurity.com/enduser-terms-0317a for more details.

from contrast.agent.middlewares.response_wrappers.base_response_wrapper import (
    BaseResponseWrapper,
)


def get_otel_attributes(response: BaseResponseWrapper) -> dict:
    """
    Returns attributes following OpenTelemetry semantic conventions for HTTP responses.

    `error.type` is intentionally not included here, since it also depends on whether
    the application raised an exception. See `WebContext._get_error_type`.
    """
    attributes = {
        "http.response.status_code": response.status_code,
    }

    if response.headers and (content_type := response.headers.get("Content-Type")):
        attributes["http.response.header.content_type"] = content_type

    return attributes


def get_body_size(response) -> int | None:
    """
    Returns the size of the response body in bytes, or None if it can't be determined.

    A valid `Content-Length` header is preferred. Otherwise, fall back to the number of
    body bytes sent through an ASGI response, or the length of a buffered body.
    """
    headers = response.headers
    if headers and (content_length := headers.get("Content-Length")) is not None:
        try:
            size = int(content_length)
        except ValueError:
            pass
        else:
            if size >= 0:
                return size

    if (body_size := getattr(response, "body_size", None)) is not None:
        return body_size

    try:
        body = response.body
    except AttributeError:
        return None
    if body is None:
        return 0
    return len(body) if isinstance(body, (bytes, bytearray)) else None
