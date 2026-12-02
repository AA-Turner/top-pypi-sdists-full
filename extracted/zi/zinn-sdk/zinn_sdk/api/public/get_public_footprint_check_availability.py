from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.public_footprint_check_availability import PublicFootprintCheckAvailability
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/public/footprint-checks",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PublicFootprintCheckAvailability | None:
    if response.status_code == 200:
        response_200 = PublicFootprintCheckAvailability.from_dict(response.json())

        return response_200

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | PublicFootprintCheckAvailability]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | PublicFootprintCheckAvailability]:
    """Whether the free public footprint check is switched on.

     **Anonymous.** The free check is **off by default** and is turned on by the platform operator. This
    read always answers, in both states, so a page can decide whether to offer the check at all: while
    `enabled` is `false` the start and read operations below answer `404`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PublicFootprintCheckAvailability]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | PublicFootprintCheckAvailability | None:
    """Whether the free public footprint check is switched on.

     **Anonymous.** The free check is **off by default** and is turned on by the platform operator. This
    read always answers, in both states, so a page can decide whether to offer the check at all: while
    `enabled` is `false` the start and read operations below answer `404`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PublicFootprintCheckAvailability
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | PublicFootprintCheckAvailability]:
    """Whether the free public footprint check is switched on.

     **Anonymous.** The free check is **off by default** and is turned on by the platform operator. This
    read always answers, in both states, so a page can decide whether to offer the check at all: while
    `enabled` is `false` the start and read operations below answer `404`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PublicFootprintCheckAvailability]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | PublicFootprintCheckAvailability | None:
    """Whether the free public footprint check is switched on.

     **Anonymous.** The free check is **off by default** and is turned on by the platform operator. This
    read always answers, in both states, so a page can decide whether to offer the check at all: while
    `enabled` is `false` the start and read operations below answer `404`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PublicFootprintCheckAvailability
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
