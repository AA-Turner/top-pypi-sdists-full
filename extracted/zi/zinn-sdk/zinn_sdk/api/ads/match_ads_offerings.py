from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.match_ads_offerings_body import MatchAdsOfferingsBody
from ...models.match_ads_offerings_response_200 import MatchAdsOfferingsResponse200
from ...types import Response


def _get_kwargs(
    *,
    body: MatchAdsOfferingsBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ads/offerings/match",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MatchAdsOfferingsResponse200 | None:
    if response.status_code == 200:
        response_200 = MatchAdsOfferingsResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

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
) -> Response[Error | MatchAdsOfferingsResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: MatchAdsOfferingsBody,
) -> Response[Error | MatchAdsOfferingsResponse200]:
    """Assign a Google Ads account's campaigns to offerings by their ads' final URLs.

     Gated on `ads.manage`; audit action `ads.offering_match`. Reads the account's ads and Performance
    Max asset groups (nothing is written to Google) and assigns each campaign whose final-URL host (or a
    parent domain) belongs to exactly one offering. A campaign a person assigned is never changed; a re-
    run changes nothing that has not moved.

    Args:
        body (MatchAdsOfferingsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MatchAdsOfferingsResponse200]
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
    body: MatchAdsOfferingsBody,
) -> Error | MatchAdsOfferingsResponse200 | None:
    """Assign a Google Ads account's campaigns to offerings by their ads' final URLs.

     Gated on `ads.manage`; audit action `ads.offering_match`. Reads the account's ads and Performance
    Max asset groups (nothing is written to Google) and assigns each campaign whose final-URL host (or a
    parent domain) belongs to exactly one offering. A campaign a person assigned is never changed; a re-
    run changes nothing that has not moved.

    Args:
        body (MatchAdsOfferingsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MatchAdsOfferingsResponse200
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: MatchAdsOfferingsBody,
) -> Response[Error | MatchAdsOfferingsResponse200]:
    """Assign a Google Ads account's campaigns to offerings by their ads' final URLs.

     Gated on `ads.manage`; audit action `ads.offering_match`. Reads the account's ads and Performance
    Max asset groups (nothing is written to Google) and assigns each campaign whose final-URL host (or a
    parent domain) belongs to exactly one offering. A campaign a person assigned is never changed; a re-
    run changes nothing that has not moved.

    Args:
        body (MatchAdsOfferingsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MatchAdsOfferingsResponse200]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: MatchAdsOfferingsBody,
) -> Error | MatchAdsOfferingsResponse200 | None:
    """Assign a Google Ads account's campaigns to offerings by their ads' final URLs.

     Gated on `ads.manage`; audit action `ads.offering_match`. Reads the account's ads and Performance
    Max asset groups (nothing is written to Google) and assigns each campaign whose final-URL host (or a
    parent domain) belongs to exactly one offering. A campaign a person assigned is never changed; a re-
    run changes nothing that has not moved.

    Args:
        body (MatchAdsOfferingsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MatchAdsOfferingsResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
