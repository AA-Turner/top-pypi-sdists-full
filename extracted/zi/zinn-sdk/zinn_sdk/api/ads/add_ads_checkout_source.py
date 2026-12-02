from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.add_ads_checkout_source_body import AddAdsCheckoutSourceBody
from ...models.ads_checkout_source import AdsCheckoutSource
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
    *,
    body: AddAdsCheckoutSourceBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ads/connections/{connection_id}/checkout-sources".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdsCheckoutSource | Error | None:
    if response.status_code == 201:
        response_201 = AdsCheckoutSource.from_dict(response.json())

        return response_201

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
) -> Response[AdsCheckoutSource | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AddAdsCheckoutSourceBody,
) -> Response[AdsCheckoutSource | Error]:
    """Add a checkout provider (Stripe, Paddle or Freemius) with its webhook signing secret.

     Gated on `ads.manage`; audit action `ads.checkout_source_added`. The signing secret (Stripe
    `whsec_…`, Paddle's notification secret, the Freemius product secret key) is stored in Vault and
    never returned. At most 20 sources per ad account; one more is a `422`
    `refusal.adsconnect.checkoutSourceLimit` (FIX-REFUSED).

    Args:
        connection_id (UUID):
        body (AddAdsCheckoutSourceBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsCheckoutSource | Error]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AddAdsCheckoutSourceBody,
) -> AdsCheckoutSource | Error | None:
    """Add a checkout provider (Stripe, Paddle or Freemius) with its webhook signing secret.

     Gated on `ads.manage`; audit action `ads.checkout_source_added`. The signing secret (Stripe
    `whsec_…`, Paddle's notification secret, the Freemius product secret key) is stored in Vault and
    never returned. At most 20 sources per ad account; one more is a `422`
    `refusal.adsconnect.checkoutSourceLimit` (FIX-REFUSED).

    Args:
        connection_id (UUID):
        body (AddAdsCheckoutSourceBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsCheckoutSource | Error
    """

    return sync_detailed(
        connection_id=connection_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AddAdsCheckoutSourceBody,
) -> Response[AdsCheckoutSource | Error]:
    """Add a checkout provider (Stripe, Paddle or Freemius) with its webhook signing secret.

     Gated on `ads.manage`; audit action `ads.checkout_source_added`. The signing secret (Stripe
    `whsec_…`, Paddle's notification secret, the Freemius product secret key) is stored in Vault and
    never returned. At most 20 sources per ad account; one more is a `422`
    `refusal.adsconnect.checkoutSourceLimit` (FIX-REFUSED).

    Args:
        connection_id (UUID):
        body (AddAdsCheckoutSourceBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsCheckoutSource | Error]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AddAdsCheckoutSourceBody,
) -> AdsCheckoutSource | Error | None:
    """Add a checkout provider (Stripe, Paddle or Freemius) with its webhook signing secret.

     Gated on `ads.manage`; audit action `ads.checkout_source_added`. The signing secret (Stripe
    `whsec_…`, Paddle's notification secret, the Freemius product secret key) is stored in Vault and
    never returned. At most 20 sources per ad account; one more is a `422`
    `refusal.adsconnect.checkoutSourceLimit` (FIX-REFUSED).

    Args:
        connection_id (UUID):
        body (AddAdsCheckoutSourceBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsCheckoutSource | Error
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
            body=body,
        )
    ).parsed
