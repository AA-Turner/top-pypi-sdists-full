from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_xero_connection_list import AdminXeroConnectionList
from ...models.error import Error
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/accounting/xero/connections",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminXeroConnectionList | Error | None:
    if response.status_code == 200:
        response_200 = AdminXeroConnectionList.from_dict(response.json())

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
) -> Response[AdminXeroConnectionList | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdminXeroConnectionList | Error]:
    """Which customer organizations hold our Xero app's connection slots.

     Every customer or reseller Xero connection on the platform, with how many of the application's
    organization slots are in use.

    ⛔ **An uncertified Xero application may connect to five organizations.** That is a ceiling on OUR
    app at Xero — not on a customer, not on a plan, and no code change lifts it. Past it the next
    customer is refused by Xero, on Xero's own consent page, after they have already granted access to
    their accounts.

    ⛔ `slotsUsed` counts connections in `connected` **and** `needs_reconnect`, and the second is the
    subtle half: a dead refresh token does **not** release the slot at Xero, so an abandoned connection
    holds capacity a paying customer needs. `occupiesSlot` says so per row, because `status` alone does
    not. Staff only; requires `billing.invoice.manage`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminXeroConnectionList | Error]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> AdminXeroConnectionList | Error | None:
    """Which customer organizations hold our Xero app's connection slots.

     Every customer or reseller Xero connection on the platform, with how many of the application's
    organization slots are in use.

    ⛔ **An uncertified Xero application may connect to five organizations.** That is a ceiling on OUR
    app at Xero — not on a customer, not on a plan, and no code change lifts it. Past it the next
    customer is refused by Xero, on Xero's own consent page, after they have already granted access to
    their accounts.

    ⛔ `slotsUsed` counts connections in `connected` **and** `needs_reconnect`, and the second is the
    subtle half: a dead refresh token does **not** release the slot at Xero, so an abandoned connection
    holds capacity a paying customer needs. `occupiesSlot` says so per row, because `status` alone does
    not. Staff only; requires `billing.invoice.manage`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminXeroConnectionList | Error
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdminXeroConnectionList | Error]:
    """Which customer organizations hold our Xero app's connection slots.

     Every customer or reseller Xero connection on the platform, with how many of the application's
    organization slots are in use.

    ⛔ **An uncertified Xero application may connect to five organizations.** That is a ceiling on OUR
    app at Xero — not on a customer, not on a plan, and no code change lifts it. Past it the next
    customer is refused by Xero, on Xero's own consent page, after they have already granted access to
    their accounts.

    ⛔ `slotsUsed` counts connections in `connected` **and** `needs_reconnect`, and the second is the
    subtle half: a dead refresh token does **not** release the slot at Xero, so an abandoned connection
    holds capacity a paying customer needs. `occupiesSlot` says so per row, because `status` alone does
    not. Staff only; requires `billing.invoice.manage`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminXeroConnectionList | Error]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> AdminXeroConnectionList | Error | None:
    """Which customer organizations hold our Xero app's connection slots.

     Every customer or reseller Xero connection on the platform, with how many of the application's
    organization slots are in use.

    ⛔ **An uncertified Xero application may connect to five organizations.** That is a ceiling on OUR
    app at Xero — not on a customer, not on a plan, and no code change lifts it. Past it the next
    customer is refused by Xero, on Xero's own consent page, after they have already granted access to
    their accounts.

    ⛔ `slotsUsed` counts connections in `connected` **and** `needs_reconnect`, and the second is the
    subtle half: a dead refresh token does **not** release the slot at Xero, so an abandoned connection
    holds capacity a paying customer needs. `occupiesSlot` says so per row, because `status` alone does
    not. Staff only; requires `billing.invoice.manage`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminXeroConnectionList | Error
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
