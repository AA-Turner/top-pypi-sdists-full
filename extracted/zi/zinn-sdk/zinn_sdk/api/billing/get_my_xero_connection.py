from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.xero_connection import XeroConnection
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    x_zinn_org: UUID | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(x_zinn_org, Unset):
        headers["X-Zinn-Org"] = str(x_zinn_org)

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/accounting/xero",
    }

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | XeroConnection | None:
    if response.status_code == 200:
        response_200 = XeroConnection.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | XeroConnection]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    x_zinn_org: UUID | Unset = UNSET,
) -> Response[Error | XeroConnection]:
    """This organization's connection to its own Xero.

     Whether this organization has connected its own Xero, which Xero organization it is pointed at, and
    how many of its invoices are waiting, synced or failed.

    ⛔ `status` distinguishes three states and they are **not** interchangeable. `not_connected` means
    they have never connected (or disconnected on purpose); `needs_reconnect` means the link existed and
    **died** — Xero ends a refresh token after 60 days of inactivity, and it also ends when someone
    removes our access in Xero. Rendering the second as the first tells a paying customer their
    connection never existed, and hides the fact that invoices are queuing behind it.

    `entitled` is reported whether or not it is true, so the screen can draw an honest upgrade prompt
    rather than an empty panel. Requires `billing.view`.

    Args:
        x_zinn_org (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | XeroConnection]
    """

    kwargs = _get_kwargs(
        x_zinn_org=x_zinn_org,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    x_zinn_org: UUID | Unset = UNSET,
) -> Error | XeroConnection | None:
    """This organization's connection to its own Xero.

     Whether this organization has connected its own Xero, which Xero organization it is pointed at, and
    how many of its invoices are waiting, synced or failed.

    ⛔ `status` distinguishes three states and they are **not** interchangeable. `not_connected` means
    they have never connected (or disconnected on purpose); `needs_reconnect` means the link existed and
    **died** — Xero ends a refresh token after 60 days of inactivity, and it also ends when someone
    removes our access in Xero. Rendering the second as the first tells a paying customer their
    connection never existed, and hides the fact that invoices are queuing behind it.

    `entitled` is reported whether or not it is true, so the screen can draw an honest upgrade prompt
    rather than an empty panel. Requires `billing.view`.

    Args:
        x_zinn_org (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | XeroConnection
    """

    return sync_detailed(
        client=client,
        x_zinn_org=x_zinn_org,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    x_zinn_org: UUID | Unset = UNSET,
) -> Response[Error | XeroConnection]:
    """This organization's connection to its own Xero.

     Whether this organization has connected its own Xero, which Xero organization it is pointed at, and
    how many of its invoices are waiting, synced or failed.

    ⛔ `status` distinguishes three states and they are **not** interchangeable. `not_connected` means
    they have never connected (or disconnected on purpose); `needs_reconnect` means the link existed and
    **died** — Xero ends a refresh token after 60 days of inactivity, and it also ends when someone
    removes our access in Xero. Rendering the second as the first tells a paying customer their
    connection never existed, and hides the fact that invoices are queuing behind it.

    `entitled` is reported whether or not it is true, so the screen can draw an honest upgrade prompt
    rather than an empty panel. Requires `billing.view`.

    Args:
        x_zinn_org (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | XeroConnection]
    """

    kwargs = _get_kwargs(
        x_zinn_org=x_zinn_org,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    x_zinn_org: UUID | Unset = UNSET,
) -> Error | XeroConnection | None:
    """This organization's connection to its own Xero.

     Whether this organization has connected its own Xero, which Xero organization it is pointed at, and
    how many of its invoices are waiting, synced or failed.

    ⛔ `status` distinguishes three states and they are **not** interchangeable. `not_connected` means
    they have never connected (or disconnected on purpose); `needs_reconnect` means the link existed and
    **died** — Xero ends a refresh token after 60 days of inactivity, and it also ends when someone
    removes our access in Xero. Rendering the second as the first tells a paying customer their
    connection never existed, and hides the fact that invoices are queuing behind it.

    `entitled` is reported whether or not it is true, so the screen can draw an honest upgrade prompt
    rather than an empty panel. Requires `billing.view`.

    Args:
        x_zinn_org (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | XeroConnection
    """

    return (
        await asyncio_detailed(
            client=client,
            x_zinn_org=x_zinn_org,
        )
    ).parsed
