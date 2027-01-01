import re
from typing import Union

import httpx

from .types import BeforeRequestContext, BeforeRequestHook

APP_ID_HEADER = "X-App-ID"
# 1-255 printable ASCII characters: a valid header value the platform stores.
SENDABLE_APP_ID = re.compile(r"[\x20-\x7e]{1,255}")


class AppIdHook(BeforeRequestHook):
    """Sends the client's ``app_id`` option as the X-App-ID header on every
    request, so the platform attributes the request's usage cost to that app.
    A header already on the request wins, and an app_id that is not a sendable
    label is skipped rather than failing the call."""

    def before_request(
        self, hook_ctx: BeforeRequestContext, request: httpx.Request
    ) -> Union[httpx.Request, Exception]:
        app_id = (hook_ctx.config.globals.app_id or "").strip()
        if SENDABLE_APP_ID.fullmatch(app_id) and APP_ID_HEADER not in request.headers:
            request.headers[APP_ID_HEADER] = app_id
        return request
