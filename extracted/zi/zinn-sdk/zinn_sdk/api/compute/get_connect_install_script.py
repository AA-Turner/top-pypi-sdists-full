from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/connect/install.sh",
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | str | None:
    if response.status_code == 200:
        response_200 = response.text
        return response_200

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | str]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | str]:
    """The connect install script (machine-to-engine; plain POSIX sh).

     Fetched by the install line on the customer's machine. The same script for everyone; the single-use
    token travels in the line's environment, never in this URL. Pull-only: it installs a 5-minute report
    timer and nothing that accepts a connection, adds no key and no user. Throttled `connect-agent`
    60/min.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | str]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | str | None:
    """The connect install script (machine-to-engine; plain POSIX sh).

     Fetched by the install line on the customer's machine. The same script for everyone; the single-use
    token travels in the line's environment, never in this URL. Pull-only: it installs a 5-minute report
    timer and nothing that accepts a connection, adds no key and no user. Throttled `connect-agent`
    60/min.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | str
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | str]:
    """The connect install script (machine-to-engine; plain POSIX sh).

     Fetched by the install line on the customer's machine. The same script for everyone; the single-use
    token travels in the line's environment, never in this URL. Pull-only: it installs a 5-minute report
    timer and nothing that accepts a connection, adds no key and no user. Throttled `connect-agent`
    60/min.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | str]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | str | None:
    """The connect install script (machine-to-engine; plain POSIX sh).

     Fetched by the install line on the customer's machine. The same script for everyone; the single-use
    token travels in the line's environment, never in this URL. Pull-only: it installs a 5-minute report
    timer and nothing that accepts a connection, adds no key and no user. Throttled `connect-agent`
    60/min.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | str
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
