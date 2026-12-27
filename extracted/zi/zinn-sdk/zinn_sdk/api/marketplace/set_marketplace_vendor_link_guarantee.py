from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.marketplace_vendor_link_guarantee import MarketplaceVendorLinkGuarantee
from ...models.set_marketplace_vendor_link_guarantee_body import SetMarketplaceVendorLinkGuaranteeBody
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: SetMarketplaceVendorLinkGuaranteeBody,
    x_zinn_org: UUID | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(x_zinn_org, Unset):
        headers["X-Zinn-Org"] = str(x_zinn_org)

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/marketplace/vendor/link-guarantee",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MarketplaceVendorLinkGuarantee | None:
    if response.status_code == 200:
        response_200 = MarketplaceVendorLinkGuarantee.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | MarketplaceVendorLinkGuarantee]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SetMarketplaceVendorLinkGuaranteeBody,
    x_zinn_org: UUID | Unset = UNSET,
) -> Response[Error | MarketplaceVendorLinkGuarantee]:
    """Set (or clear) the seller-wide guarantee term.

     Requires `marketplace.sell` in the seller's organisation. `term` is `three_months`, `six_months`,
    `twelve_months`, `twentyfour_months` or `lifetime`; an empty string clears it back to the 12-month
    default. A listing's own term always wins, and a term longer than the sold link is shown as 12
    months on that listing. The seller's live listings are re-projected so public pages show it.

    Args:
        x_zinn_org (UUID | Unset):
        body (SetMarketplaceVendorLinkGuaranteeBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceVendorLinkGuarantee]
    """

    kwargs = _get_kwargs(
        body=body,
        x_zinn_org=x_zinn_org,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: SetMarketplaceVendorLinkGuaranteeBody,
    x_zinn_org: UUID | Unset = UNSET,
) -> Error | MarketplaceVendorLinkGuarantee | None:
    """Set (or clear) the seller-wide guarantee term.

     Requires `marketplace.sell` in the seller's organisation. `term` is `three_months`, `six_months`,
    `twelve_months`, `twentyfour_months` or `lifetime`; an empty string clears it back to the 12-month
    default. A listing's own term always wins, and a term longer than the sold link is shown as 12
    months on that listing. The seller's live listings are re-projected so public pages show it.

    Args:
        x_zinn_org (UUID | Unset):
        body (SetMarketplaceVendorLinkGuaranteeBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceVendorLinkGuarantee
    """

    return sync_detailed(
        client=client,
        body=body,
        x_zinn_org=x_zinn_org,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SetMarketplaceVendorLinkGuaranteeBody,
    x_zinn_org: UUID | Unset = UNSET,
) -> Response[Error | MarketplaceVendorLinkGuarantee]:
    """Set (or clear) the seller-wide guarantee term.

     Requires `marketplace.sell` in the seller's organisation. `term` is `three_months`, `six_months`,
    `twelve_months`, `twentyfour_months` or `lifetime`; an empty string clears it back to the 12-month
    default. A listing's own term always wins, and a term longer than the sold link is shown as 12
    months on that listing. The seller's live listings are re-projected so public pages show it.

    Args:
        x_zinn_org (UUID | Unset):
        body (SetMarketplaceVendorLinkGuaranteeBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceVendorLinkGuarantee]
    """

    kwargs = _get_kwargs(
        body=body,
        x_zinn_org=x_zinn_org,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: SetMarketplaceVendorLinkGuaranteeBody,
    x_zinn_org: UUID | Unset = UNSET,
) -> Error | MarketplaceVendorLinkGuarantee | None:
    """Set (or clear) the seller-wide guarantee term.

     Requires `marketplace.sell` in the seller's organisation. `term` is `three_months`, `six_months`,
    `twelve_months`, `twentyfour_months` or `lifetime`; an empty string clears it back to the 12-month
    default. A listing's own term always wins, and a term longer than the sold link is shown as 12
    months on that listing. The seller's live listings are re-projected so public pages show it.

    Args:
        x_zinn_org (UUID | Unset):
        body (SetMarketplaceVendorLinkGuaranteeBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceVendorLinkGuarantee
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            x_zinn_org=x_zinn_org,
        )
    ).parsed
