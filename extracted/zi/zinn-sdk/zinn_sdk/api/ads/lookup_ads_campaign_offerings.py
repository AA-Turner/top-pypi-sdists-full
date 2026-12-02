from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.lookup_ads_campaign_offerings_body import LookupAdsCampaignOfferingsBody
from ...models.lookup_ads_campaign_offerings_response_200 import LookupAdsCampaignOfferingsResponse200
from ...types import Response


def _get_kwargs(
    *,
    body: LookupAdsCampaignOfferingsBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ads/campaign-offerings/lookup",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | LookupAdsCampaignOfferingsResponse200 | None:
    if response.status_code == 200:
        response_200 = LookupAdsCampaignOfferingsResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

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
) -> Response[Error | LookupAdsCampaignOfferingsResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: LookupAdsCampaignOfferingsBody,
) -> Response[Error | LookupAdsCampaignOfferingsResponse200]:
    """Which offering each of many campaigns advertises, in one call.

     Gated on `ads.view`. Up to 5,000 pairs, answered in one database query. A campaign with no offering
    answers `offering_id: null` (Unassigned). `source` is `auto`, `person` or `launch`.

    Args:
        body (LookupAdsCampaignOfferingsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | LookupAdsCampaignOfferingsResponse200]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: LookupAdsCampaignOfferingsBody,
) -> Error | LookupAdsCampaignOfferingsResponse200 | None:
    """Which offering each of many campaigns advertises, in one call.

     Gated on `ads.view`. Up to 5,000 pairs, answered in one database query. A campaign with no offering
    answers `offering_id: null` (Unassigned). `source` is `auto`, `person` or `launch`.

    Args:
        body (LookupAdsCampaignOfferingsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | LookupAdsCampaignOfferingsResponse200
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: LookupAdsCampaignOfferingsBody,
) -> Response[Error | LookupAdsCampaignOfferingsResponse200]:
    """Which offering each of many campaigns advertises, in one call.

     Gated on `ads.view`. Up to 5,000 pairs, answered in one database query. A campaign with no offering
    answers `offering_id: null` (Unassigned). `source` is `auto`, `person` or `launch`.

    Args:
        body (LookupAdsCampaignOfferingsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | LookupAdsCampaignOfferingsResponse200]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: LookupAdsCampaignOfferingsBody,
) -> Error | LookupAdsCampaignOfferingsResponse200 | None:
    """Which offering each of many campaigns advertises, in one call.

     Gated on `ads.view`. Up to 5,000 pairs, answered in one database query. A campaign with no offering
    answers `offering_id: null` (Unassigned). `source` is `auto`, `person` or `launch`.

    Args:
        body (LookupAdsCampaignOfferingsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | LookupAdsCampaignOfferingsResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
