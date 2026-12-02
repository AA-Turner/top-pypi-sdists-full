from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.marketplace_vendor_profile import MarketplaceVendorProfile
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
        "url": "/v1/marketplace/vendor/profile",
    }

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MarketplaceVendorProfile | None:
    if response.status_code == 200:
        response_200 = MarketplaceVendorProfile.from_dict(response.json())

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
) -> Response[Error | MarketplaceVendorProfile]:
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
) -> Response[Error | MarketplaceVendorProfile]:
    """Whether this account sells on the marketplace, and where its file is.

     The one call a dashboard makes to decide what to render. `registered: false` is a normal answer, not
    an error — most customers are not sellers.

    ⛔ D51530: when `X-Zinn-Org` (or `org_id`) names an organisation, the answer is for THAT organisation
    only — `registered: false` if it has no seller row, never another org's row. A named organisation
    outside the caller's scope is `403`.

    Args:
        x_zinn_org (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceVendorProfile]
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
) -> Error | MarketplaceVendorProfile | None:
    """Whether this account sells on the marketplace, and where its file is.

     The one call a dashboard makes to decide what to render. `registered: false` is a normal answer, not
    an error — most customers are not sellers.

    ⛔ D51530: when `X-Zinn-Org` (or `org_id`) names an organisation, the answer is for THAT organisation
    only — `registered: false` if it has no seller row, never another org's row. A named organisation
    outside the caller's scope is `403`.

    Args:
        x_zinn_org (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceVendorProfile
    """

    return sync_detailed(
        client=client,
        x_zinn_org=x_zinn_org,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    x_zinn_org: UUID | Unset = UNSET,
) -> Response[Error | MarketplaceVendorProfile]:
    """Whether this account sells on the marketplace, and where its file is.

     The one call a dashboard makes to decide what to render. `registered: false` is a normal answer, not
    an error — most customers are not sellers.

    ⛔ D51530: when `X-Zinn-Org` (or `org_id`) names an organisation, the answer is for THAT organisation
    only — `registered: false` if it has no seller row, never another org's row. A named organisation
    outside the caller's scope is `403`.

    Args:
        x_zinn_org (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceVendorProfile]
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
) -> Error | MarketplaceVendorProfile | None:
    """Whether this account sells on the marketplace, and where its file is.

     The one call a dashboard makes to decide what to render. `registered: false` is a normal answer, not
    an error — most customers are not sellers.

    ⛔ D51530: when `X-Zinn-Org` (or `org_id`) names an organisation, the answer is for THAT organisation
    only — `registered: false` if it has no seller row, never another org's row. A named organisation
    outside the caller's scope is `403`.

    Args:
        x_zinn_org (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceVendorProfile
    """

    return (
        await asyncio_detailed(
            client=client,
            x_zinn_org=x_zinn_org,
        )
    ).parsed
