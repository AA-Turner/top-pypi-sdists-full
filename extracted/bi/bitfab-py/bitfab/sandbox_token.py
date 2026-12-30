from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any, Protocol, Union

SANDBOX_TOKEN_HEADER = "x-bitfab-sandbox-token"
SANDBOX_TOKEN_VARIABLE = "bitfab_sandbox_token"


class _HeadersLike(Protocol):
    def items(self) -> Iterable[tuple[Any, Any]]: ...


RequestHeaders = Union[Mapping[str, Any], _HeadersLike]


def _is_usable_token(value: Any) -> bool:
    if not isinstance(value, str):
        return False
    text = value.strip()
    return text != "" and not (text.startswith("{{") and text.endswith("}}"))


def _mapping_at(value: Any, key: str) -> Any:
    return value.get(key) if isinstance(value, Mapping) else None


def _body_carries_token(body: Any) -> bool:
    places = (
        _mapping_at(_mapping_at(body, "call"), "retell_llm_dynamic_variables"),
        _mapping_at(body, "retell_llm_dynamic_variables"),
        _mapping_at(body, "args"),
        body,
    )
    return any(
        _is_usable_token(_mapping_at(place, SANDBOX_TOKEN_VARIABLE)) for place in places
    )


def _headers_carry_token(headers: RequestHeaders | None) -> bool:
    if headers is None:
        return False
    for name, value in headers.items():
        if str(name).lower() != SANDBOX_TOKEN_HEADER:
            continue
        values = value if isinstance(value, (list, tuple)) else [value]
        if any(_is_usable_token(candidate) for candidate in values):
            return True
    return False


def carries_sandbox_token(
    *, body: Any = None, headers: RequestHeaders | None = None
) -> bool:
    """Whether a request came from a Bitfab scenario run whose writes must stay in a sandbox.

    Needs no API key and no ``Bitfab`` client, and calls nothing, so a server
    can refuse the request instead of running it against its real database::

        if carries_sandbox_token(body=body, headers=request.headers):
            return JSONResponse(
                {"error": "Scenario runs not supported"}, status_code=503
            )

    It does not check that the token is valid, so an expired or forged one is
    also ``True``. A Retell variable that was never filled in
    (``{{bitfab_sandbox_token}}``) is ``False``.

    Args:
        body: The parsed JSON body, such as the one Retell posts to a custom
            function. A token in unparsed text or bytes is not found.
        headers: The request's headers, as a ``dict`` or your web framework's
            headers object. Names match in any case.
    """
    return _headers_carry_token(headers) or _body_carries_token(body)
