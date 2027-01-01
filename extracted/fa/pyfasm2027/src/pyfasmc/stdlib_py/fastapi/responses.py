"""Pure-FASM `fastapi.responses` HTTP response classes."""

from __future__ import annotations


class Response:
    content: str
    status_code: int
    media_type: str
    location: str
    set_cookies: list[str]
    headers: dict[str, str]

    def __init__(
        self,
        content: str = "",
        status_code: int = 200,
        media_type: str = "text/plain; charset=utf-8",
        headers: dict[str, str] | None = None,
    ) -> None:
        self.content = content
        self.status_code = status_code
        self.media_type = media_type
        self.location = ""
        self.set_cookies = []
        self.headers = headers if headers is not None else {}

    def set_cookie(
        self,
        key: str,
        value: str,
        max_age: int = -1,
        httponly: bool = False,
        samesite: str = "",
    ) -> None:
        part: str = key + "=" + value + "; Path=/"
        if max_age >= 0:
            part = part + "; Max-Age=" + str(max_age)
        if httponly:
            part = part + "; HttpOnly"
        if len(samesite) > 0:
            part = part + "; SameSite=" + samesite
        self.set_cookies.append(part)

    def delete_cookie(self, key: str) -> None:
        self.set_cookies.append(key + "=; Path=/; Max-Age=0")


class JSONResponse(Response):
    def __init__(self, content: str, status_code: int = 200) -> None:
        super().__init__(content, status_code, "application/json; charset=utf-8")


class PlainTextResponse(Response):
    def __init__(self, content: str, status_code: int = 200) -> None:
        super().__init__(content, status_code, "text/plain; charset=utf-8")


class HTMLResponse(Response):
    def __init__(self, content: str, status_code: int = 200) -> None:
        super().__init__(content, status_code, "text/html; charset=utf-8")


class RedirectResponse(Response):
    def __init__(self, url: str, status_code: int = 307) -> None:
        super().__init__("", status_code, "text/plain; charset=utf-8")
        self.location = url
