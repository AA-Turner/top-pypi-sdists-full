from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.xero_invoice_link_list import XeroInvoiceLinkList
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
        "url": "/v1/accounting/xero/invoices",
    }

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | XeroInvoiceLinkList | None:
    if response.status_code == 200:
        response_200 = XeroInvoiceLinkList.from_dict(response.json())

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
) -> Response[Error | XeroInvoiceLinkList]:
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
) -> Response[Error | XeroInvoiceLinkList]:
    """Which of this organization's invoices are in its Xero.

     Every invoice the connection knows about, newest first, with its state and — where it failed or was
    not sent — the reason.

    ⭐ States other than `synced` are listed deliberately. An invoice that is simply absent from a list
    is indistinguishable from one the sync never saw, so a customer could not tell a deliberate skip
    from a bug. `total` is the true count, which may exceed the number of items returned. Requires
    `billing.view`.

    Args:
        x_zinn_org (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | XeroInvoiceLinkList]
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
) -> Error | XeroInvoiceLinkList | None:
    """Which of this organization's invoices are in its Xero.

     Every invoice the connection knows about, newest first, with its state and — where it failed or was
    not sent — the reason.

    ⭐ States other than `synced` are listed deliberately. An invoice that is simply absent from a list
    is indistinguishable from one the sync never saw, so a customer could not tell a deliberate skip
    from a bug. `total` is the true count, which may exceed the number of items returned. Requires
    `billing.view`.

    Args:
        x_zinn_org (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | XeroInvoiceLinkList
    """

    return sync_detailed(
        client=client,
        x_zinn_org=x_zinn_org,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    x_zinn_org: UUID | Unset = UNSET,
) -> Response[Error | XeroInvoiceLinkList]:
    """Which of this organization's invoices are in its Xero.

     Every invoice the connection knows about, newest first, with its state and — where it failed or was
    not sent — the reason.

    ⭐ States other than `synced` are listed deliberately. An invoice that is simply absent from a list
    is indistinguishable from one the sync never saw, so a customer could not tell a deliberate skip
    from a bug. `total` is the true count, which may exceed the number of items returned. Requires
    `billing.view`.

    Args:
        x_zinn_org (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | XeroInvoiceLinkList]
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
) -> Error | XeroInvoiceLinkList | None:
    """Which of this organization's invoices are in its Xero.

     Every invoice the connection knows about, newest first, with its state and — where it failed or was
    not sent — the reason.

    ⭐ States other than `synced` are listed deliberately. An invoice that is simply absent from a list
    is indistinguishable from one the sync never saw, so a customer could not tell a deliberate skip
    from a bug. `total` is the true count, which may exceed the number of items returned. Requires
    `billing.view`.

    Args:
        x_zinn_org (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | XeroInvoiceLinkList
    """

    return (
        await asyncio_detailed(
            client=client,
            x_zinn_org=x_zinn_org,
        )
    ).parsed
