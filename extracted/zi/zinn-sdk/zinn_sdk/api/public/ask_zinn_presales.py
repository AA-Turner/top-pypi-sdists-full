from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.presales_answer import PresalesAnswer
from ...models.presales_ask_request import PresalesAskRequest
from ...types import Response


def _get_kwargs(
    *,
    body: PresalesAskRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/public/assistant/ask",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | PresalesAnswer | None:
    if response.status_code == 200:
        response_200 = PresalesAnswer.from_dict(response.json())

        return response_200

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | PresalesAnswer]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: PresalesAskRequest,
) -> Response[Error | PresalesAnswer]:
    """Ask Zinn® a pre-sales question — no account, one grounded answer.

     **Anonymous** — no credential, no tenant, nothing stored. The public half of Ask Zinn®: a visitor
    deciding whether to buy asks a question, and the answer is built from PUBLISHED knowledge-base
    articles plus the LIVE catalogue read at request time, so a price it quotes is the price the engine
    will charge.

    ⛔ It answers only from that material. `grounded: false` is the assistant saying it could not — a
    **successful** response whose correct rendering is a route to a human, never an error banner. A
    client that renders it as a failure has inverted the one property this surface exists to give
    (§2.44, §2.57).

    ⛔ It cannot read a site, a ticket, an invoice or an org: no identifier for one is accepted anywhere
    on this path. Anything about an existing account comes back `grounded: false`.

    ⛔ `history` is supplied by the CALLER because nothing is persisted — there is no account to hang a
    conversation on. It is bounded here and again in the engine.

    Charged against a fail-closed per-IP and global budget before the body is parsed, because every call
    is a paid model call.

    Args:
        body (PresalesAskRequest): One pre-sales question, plus whatever the caller is holding of
            the thread.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PresalesAnswer]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: PresalesAskRequest,
) -> Error | PresalesAnswer | None:
    """Ask Zinn® a pre-sales question — no account, one grounded answer.

     **Anonymous** — no credential, no tenant, nothing stored. The public half of Ask Zinn®: a visitor
    deciding whether to buy asks a question, and the answer is built from PUBLISHED knowledge-base
    articles plus the LIVE catalogue read at request time, so a price it quotes is the price the engine
    will charge.

    ⛔ It answers only from that material. `grounded: false` is the assistant saying it could not — a
    **successful** response whose correct rendering is a route to a human, never an error banner. A
    client that renders it as a failure has inverted the one property this surface exists to give
    (§2.44, §2.57).

    ⛔ It cannot read a site, a ticket, an invoice or an org: no identifier for one is accepted anywhere
    on this path. Anything about an existing account comes back `grounded: false`.

    ⛔ `history` is supplied by the CALLER because nothing is persisted — there is no account to hang a
    conversation on. It is bounded here and again in the engine.

    Charged against a fail-closed per-IP and global budget before the body is parsed, because every call
    is a paid model call.

    Args:
        body (PresalesAskRequest): One pre-sales question, plus whatever the caller is holding of
            the thread.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PresalesAnswer
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: PresalesAskRequest,
) -> Response[Error | PresalesAnswer]:
    """Ask Zinn® a pre-sales question — no account, one grounded answer.

     **Anonymous** — no credential, no tenant, nothing stored. The public half of Ask Zinn®: a visitor
    deciding whether to buy asks a question, and the answer is built from PUBLISHED knowledge-base
    articles plus the LIVE catalogue read at request time, so a price it quotes is the price the engine
    will charge.

    ⛔ It answers only from that material. `grounded: false` is the assistant saying it could not — a
    **successful** response whose correct rendering is a route to a human, never an error banner. A
    client that renders it as a failure has inverted the one property this surface exists to give
    (§2.44, §2.57).

    ⛔ It cannot read a site, a ticket, an invoice or an org: no identifier for one is accepted anywhere
    on this path. Anything about an existing account comes back `grounded: false`.

    ⛔ `history` is supplied by the CALLER because nothing is persisted — there is no account to hang a
    conversation on. It is bounded here and again in the engine.

    Charged against a fail-closed per-IP and global budget before the body is parsed, because every call
    is a paid model call.

    Args:
        body (PresalesAskRequest): One pre-sales question, plus whatever the caller is holding of
            the thread.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PresalesAnswer]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: PresalesAskRequest,
) -> Error | PresalesAnswer | None:
    """Ask Zinn® a pre-sales question — no account, one grounded answer.

     **Anonymous** — no credential, no tenant, nothing stored. The public half of Ask Zinn®: a visitor
    deciding whether to buy asks a question, and the answer is built from PUBLISHED knowledge-base
    articles plus the LIVE catalogue read at request time, so a price it quotes is the price the engine
    will charge.

    ⛔ It answers only from that material. `grounded: false` is the assistant saying it could not — a
    **successful** response whose correct rendering is a route to a human, never an error banner. A
    client that renders it as a failure has inverted the one property this surface exists to give
    (§2.44, §2.57).

    ⛔ It cannot read a site, a ticket, an invoice or an org: no identifier for one is accepted anywhere
    on this path. Anything about an existing account comes back `grounded: false`.

    ⛔ `history` is supplied by the CALLER because nothing is persisted — there is no account to hang a
    conversation on. It is bounded here and again in the engine.

    Charged against a fail-closed per-IP and global budget before the body is parsed, because every call
    is a paid model call.

    Args:
        body (PresalesAskRequest): One pre-sales question, plus whatever the caller is holding of
            the thread.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PresalesAnswer
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
