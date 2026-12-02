from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.xero_connection_health import XeroConnectionHealth
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/accounting/xero/connection",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | XeroConnectionHealth | None:
    if response.status_code == 200:
        response_200 = XeroConnectionHealth.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | XeroConnectionHealth]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | XeroConnectionHealth]:
    """Is Xero connected, and is it healthy (staff).

     docs/311 §4. Reports the failure states as loudly as the healthy one — a screen that can only say
    "connected" cannot tell an operator that the consent lapsed six weeks ago, which is the exact
    failure this integration dies of.

    ⛔ Xero's refresh token expires after **60 days of inactivity**, so `last_refresh_at` is the number
    that matters and it is returned even when the status is healthy.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | XeroConnectionHealth]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | XeroConnectionHealth | None:
    """Is Xero connected, and is it healthy (staff).

     docs/311 §4. Reports the failure states as loudly as the healthy one — a screen that can only say
    "connected" cannot tell an operator that the consent lapsed six weeks ago, which is the exact
    failure this integration dies of.

    ⛔ Xero's refresh token expires after **60 days of inactivity**, so `last_refresh_at` is the number
    that matters and it is returned even when the status is healthy.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | XeroConnectionHealth
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | XeroConnectionHealth]:
    """Is Xero connected, and is it healthy (staff).

     docs/311 §4. Reports the failure states as loudly as the healthy one — a screen that can only say
    "connected" cannot tell an operator that the consent lapsed six weeks ago, which is the exact
    failure this integration dies of.

    ⛔ Xero's refresh token expires after **60 days of inactivity**, so `last_refresh_at` is the number
    that matters and it is returned even when the status is healthy.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | XeroConnectionHealth]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | XeroConnectionHealth | None:
    """Is Xero connected, and is it healthy (staff).

     docs/311 §4. Reports the failure states as loudly as the healthy one — a screen that can only say
    "connected" cannot tell an operator that the consent lapsed six weeks ago, which is the exact
    failure this integration dies of.

    ⛔ Xero's refresh token expires after **60 days of inactivity**, so `last_refresh_at` is the number
    that matters and it is returned even when the status is healthy.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | XeroConnectionHealth
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
