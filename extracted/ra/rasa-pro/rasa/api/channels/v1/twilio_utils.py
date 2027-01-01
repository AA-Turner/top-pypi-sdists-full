from typing import Optional, Text

from sanic.request import Request
from twilio.request_validator import RequestValidator


def is_twilio_request_valid(
    request: Request,
    request_validator: Optional[RequestValidator],
    request_url: Optional[Text] = None,
) -> bool:
    """Check the Twilio signature for an incoming request."""
    signature = request.headers.get("X-Twilio-Signature", "")
    if not signature or request_validator is None:
        return False

    url = request_url or _request_url(request)
    return request_validator.validate(url, request.form, signature)


def _request_url(request: Request) -> Text:
    scheme = request.headers.get("x-forwarded-proto", request.scheme)
    if request.headers.get("upgrade", "").lower() == "websocket":
        scheme = scheme.replace("https", "wss").replace("http", "ws")
    host = request.headers.get("x-forwarded-host", request.host)
    url = f"{scheme}://{host}{request.path}"
    if request.query_string:
        url = f"{url}?{request.query_string}"
    return url
