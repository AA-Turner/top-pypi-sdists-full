from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.xero_authorize_url import XeroAuthorizeUrl
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    x_zinn_org: UUID | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(x_zinn_org, Unset):
        headers["X-Zinn-Org"] = str(x_zinn_org)

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/accounting/xero/connect",
    }

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | XeroAuthorizeUrl | None:
    if response.status_code == 200:
        response_200 = XeroAuthorizeUrl.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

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
) -> Response[Error | XeroAuthorizeUrl]:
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
) -> Response[Error | XeroAuthorizeUrl]:
    """Begin connecting this organization's Xero.

     Returns the Xero authorization URL to send the customer to. The URL carries a signed, short-lived
    `state` that names the organization and the actor — the callback has no other authority, because
    Xero redirects a browser to it with no credential of ours.

    `409 ACCOUNTING_CONNECTION_REFUSED` means **our** Xero application has no free organization slot,
    not that the caller did anything wrong. `422 FEATURE_NOT_INCLUDED` means the plan does not include
    accounting sync and it has not been bought as an add-on. Requires `billing.invoice.manage`.

    Args:
        x_zinn_org (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | XeroAuthorizeUrl]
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
) -> Error | XeroAuthorizeUrl | None:
    """Begin connecting this organization's Xero.

     Returns the Xero authorization URL to send the customer to. The URL carries a signed, short-lived
    `state` that names the organization and the actor — the callback has no other authority, because
    Xero redirects a browser to it with no credential of ours.

    `409 ACCOUNTING_CONNECTION_REFUSED` means **our** Xero application has no free organization slot,
    not that the caller did anything wrong. `422 FEATURE_NOT_INCLUDED` means the plan does not include
    accounting sync and it has not been bought as an add-on. Requires `billing.invoice.manage`.

    Args:
        x_zinn_org (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | XeroAuthorizeUrl
    """

    return sync_detailed(
        client=client,
        x_zinn_org=x_zinn_org,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    x_zinn_org: UUID | Unset = UNSET,
) -> Response[Error | XeroAuthorizeUrl]:
    """Begin connecting this organization's Xero.

     Returns the Xero authorization URL to send the customer to. The URL carries a signed, short-lived
    `state` that names the organization and the actor — the callback has no other authority, because
    Xero redirects a browser to it with no credential of ours.

    `409 ACCOUNTING_CONNECTION_REFUSED` means **our** Xero application has no free organization slot,
    not that the caller did anything wrong. `422 FEATURE_NOT_INCLUDED` means the plan does not include
    accounting sync and it has not been bought as an add-on. Requires `billing.invoice.manage`.

    Args:
        x_zinn_org (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | XeroAuthorizeUrl]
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
) -> Error | XeroAuthorizeUrl | None:
    """Begin connecting this organization's Xero.

     Returns the Xero authorization URL to send the customer to. The URL carries a signed, short-lived
    `state` that names the organization and the actor — the callback has no other authority, because
    Xero redirects a browser to it with no credential of ours.

    `409 ACCOUNTING_CONNECTION_REFUSED` means **our** Xero application has no free organization slot,
    not that the caller did anything wrong. `422 FEATURE_NOT_INCLUDED` means the plan does not include
    accounting sync and it has not been bought as an add-on. Requires `billing.invoice.manage`.

    Args:
        x_zinn_org (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | XeroAuthorizeUrl
    """

    return (
        await asyncio_detailed(
            client=client,
            x_zinn_org=x_zinn_org,
        )
    ).parsed
