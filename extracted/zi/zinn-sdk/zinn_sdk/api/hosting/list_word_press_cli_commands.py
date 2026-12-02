from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.word_press_cli_command_list import WordPressCliCommandList
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/wordpress/cli-commands",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | WordPressCliCommandList | None:
    if response.status_code == 200:
        response_200 = WordPressCliCommandList.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | WordPressCliCommandList]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | WordPressCliCommandList]:
    """The WP-CLI commands the console will run.

     The allow-list, served rather than copied into each client.

    ⛔ A client-side copy is a second authority that starts identical and drifts: the day a command is
    added, a stale client keeps refusing it while the engine runs it happily, and the day one is removed
    the client offers a command that answers `422`.

    Platform-wide and identical for every customer; names no site. Requires authentication only.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | WordPressCliCommandList]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | WordPressCliCommandList | None:
    """The WP-CLI commands the console will run.

     The allow-list, served rather than copied into each client.

    ⛔ A client-side copy is a second authority that starts identical and drifts: the day a command is
    added, a stale client keeps refusing it while the engine runs it happily, and the day one is removed
    the client offers a command that answers `422`.

    Platform-wide and identical for every customer; names no site. Requires authentication only.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | WordPressCliCommandList
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | WordPressCliCommandList]:
    """The WP-CLI commands the console will run.

     The allow-list, served rather than copied into each client.

    ⛔ A client-side copy is a second authority that starts identical and drifts: the day a command is
    added, a stale client keeps refusing it while the engine runs it happily, and the day one is removed
    the client offers a command that answers `422`.

    Platform-wide and identical for every customer; names no site. Requires authentication only.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | WordPressCliCommandList]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | WordPressCliCommandList | None:
    """The WP-CLI commands the console will run.

     The allow-list, served rather than copied into each client.

    ⛔ A client-side copy is a second authority that starts identical and drifts: the day a command is
    added, a stale client keeps refusing it while the engine runs it happily, and the day one is removed
    the client offers a command that answers `422`.

    Platform-wide and identical for every customer; names no site. Requires authentication only.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | WordPressCliCommandList
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
