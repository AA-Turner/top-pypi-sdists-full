from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.boost_cancel_result import BoostCancelResult
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    external_id: str,
    purchase_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/partner/customers/{external_id}/boosts/{purchase_id}/cancel".format(
            external_id=quote(str(external_id), safe=""),
            purchase_id=quote(str(purchase_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> BoostCancelResult | Error | None:
    if response.status_code == 200:
        response_200 = BoostCancelResult.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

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
) -> Response[BoostCancelResult | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    external_id: str,
    purchase_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[BoostCancelResult | Error]:
    """Remove a customer's performance boost at the end of its paid month.

     The partner twin of `cancelBoostPurchase`: the boost keeps working until `ends_at` (the end of its
    paid month), then the site drops back to its plan's limits; nothing is refunded. `purchaseId` is the
    boost's id — `getPartnerSiteResources.held.id`, or the `purchase_id` on the order line that bought
    it. **It cannot touch a plan**: only a performance-boost purchase is accepted (`422 not_a_boost`
    otherwise), and a subscription is not a purchase. Refusals (`details[0].code`): `not_a_boost`,
    `not_owned` (another of your customers), `already_cancelled` (removal already scheduled),
    `already_ended`; an id you cannot reach is a `404`. Requires `partner.domains`.

    Args:
        external_id (str):
        purchase_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BoostCancelResult | Error]
    """

    kwargs = _get_kwargs(
        external_id=external_id,
        purchase_id=purchase_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    external_id: str,
    purchase_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> BoostCancelResult | Error | None:
    """Remove a customer's performance boost at the end of its paid month.

     The partner twin of `cancelBoostPurchase`: the boost keeps working until `ends_at` (the end of its
    paid month), then the site drops back to its plan's limits; nothing is refunded. `purchaseId` is the
    boost's id — `getPartnerSiteResources.held.id`, or the `purchase_id` on the order line that bought
    it. **It cannot touch a plan**: only a performance-boost purchase is accepted (`422 not_a_boost`
    otherwise), and a subscription is not a purchase. Refusals (`details[0].code`): `not_a_boost`,
    `not_owned` (another of your customers), `already_cancelled` (removal already scheduled),
    `already_ended`; an id you cannot reach is a `404`. Requires `partner.domains`.

    Args:
        external_id (str):
        purchase_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BoostCancelResult | Error
    """

    return sync_detailed(
        external_id=external_id,
        purchase_id=purchase_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    external_id: str,
    purchase_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[BoostCancelResult | Error]:
    """Remove a customer's performance boost at the end of its paid month.

     The partner twin of `cancelBoostPurchase`: the boost keeps working until `ends_at` (the end of its
    paid month), then the site drops back to its plan's limits; nothing is refunded. `purchaseId` is the
    boost's id — `getPartnerSiteResources.held.id`, or the `purchase_id` on the order line that bought
    it. **It cannot touch a plan**: only a performance-boost purchase is accepted (`422 not_a_boost`
    otherwise), and a subscription is not a purchase. Refusals (`details[0].code`): `not_a_boost`,
    `not_owned` (another of your customers), `already_cancelled` (removal already scheduled),
    `already_ended`; an id you cannot reach is a `404`. Requires `partner.domains`.

    Args:
        external_id (str):
        purchase_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BoostCancelResult | Error]
    """

    kwargs = _get_kwargs(
        external_id=external_id,
        purchase_id=purchase_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    external_id: str,
    purchase_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> BoostCancelResult | Error | None:
    """Remove a customer's performance boost at the end of its paid month.

     The partner twin of `cancelBoostPurchase`: the boost keeps working until `ends_at` (the end of its
    paid month), then the site drops back to its plan's limits; nothing is refunded. `purchaseId` is the
    boost's id — `getPartnerSiteResources.held.id`, or the `purchase_id` on the order line that bought
    it. **It cannot touch a plan**: only a performance-boost purchase is accepted (`422 not_a_boost`
    otherwise), and a subscription is not a purchase. Refusals (`details[0].code`): `not_a_boost`,
    `not_owned` (another of your customers), `already_cancelled` (removal already scheduled),
    `already_ended`; an id you cannot reach is a `404`. Requires `partner.domains`.

    Args:
        external_id (str):
        purchase_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BoostCancelResult | Error
    """

    return (
        await asyncio_detailed(
            external_id=external_id,
            purchase_id=purchase_id,
            client=client,
        )
    ).parsed
