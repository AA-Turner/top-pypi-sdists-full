"""Pure-FASM compiled `urllib.error` compatibility exception markers."""

from __future__ import annotations


class URLError:
    """Compatibility marker for `urllib.error.URLError`."""

    reason: str

    def __init__(self, reason: str = "") -> None:
        self.reason = reason


class HTTPError(URLError):
    """Compatibility marker for `urllib.error.HTTPError`."""

    code: int
    msg: str
    url: str

    def __init__(self, url: str = "", code: int = 0, msg: str = "") -> None:
        super().__init__(msg)
        self.url = url
        self.code = code
        self.msg = msg
