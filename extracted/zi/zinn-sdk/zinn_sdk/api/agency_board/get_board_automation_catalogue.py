from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.board_automation_catalogue import BoardAutomationCatalogue
from ...models.error import Error
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/agency/board-automation-catalogue",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> BoardAutomationCatalogue | Error | None:
    if response.status_code == 200:
        response_200 = BoardAutomationCatalogue.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[BoardAutomationCatalogue | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[BoardAutomationCatalogue | Error]:
    """What a rule can be built out of.

     Every trigger, condition operator, action and platform event this engine understands, with the
    context fields each trigger publishes.

    ⛔ The rule builder reads THIS rather than carrying its own copy of the list. A hardcoded copy in the
    console is a second source of truth that goes stale the first time a lane adds a trigger — and it
    goes stale silently, because the builder still renders and simply does not offer the new one.

    Not board-scoped: the catalogue is the same for every board.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BoardAutomationCatalogue | Error]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> BoardAutomationCatalogue | Error | None:
    """What a rule can be built out of.

     Every trigger, condition operator, action and platform event this engine understands, with the
    context fields each trigger publishes.

    ⛔ The rule builder reads THIS rather than carrying its own copy of the list. A hardcoded copy in the
    console is a second source of truth that goes stale the first time a lane adds a trigger — and it
    goes stale silently, because the builder still renders and simply does not offer the new one.

    Not board-scoped: the catalogue is the same for every board.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BoardAutomationCatalogue | Error
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[BoardAutomationCatalogue | Error]:
    """What a rule can be built out of.

     Every trigger, condition operator, action and platform event this engine understands, with the
    context fields each trigger publishes.

    ⛔ The rule builder reads THIS rather than carrying its own copy of the list. A hardcoded copy in the
    console is a second source of truth that goes stale the first time a lane adds a trigger — and it
    goes stale silently, because the builder still renders and simply does not offer the new one.

    Not board-scoped: the catalogue is the same for every board.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BoardAutomationCatalogue | Error]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> BoardAutomationCatalogue | Error | None:
    """What a rule can be built out of.

     Every trigger, condition operator, action and platform event this engine understands, with the
    context fields each trigger publishes.

    ⛔ The rule builder reads THIS rather than carrying its own copy of the list. A hardcoded copy in the
    console is a second source of truth that goes stale the first time a lane adds a trigger — and it
    goes stale silently, because the builder still renders and simply does not offer the new one.

    Not board-scoped: the catalogue is the same for every board.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BoardAutomationCatalogue | Error
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
