from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_audience import AdsAudience
from ...models.create_ads_audience_body import CreateAdsAudienceBody
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
    *,
    body: CreateAdsAudienceBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ads/connections/{connection_id}/audiences".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> AdsAudience | Error | None:
    if response.status_code == 201:
        response_201 = AdsAudience.from_dict(response.json())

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[AdsAudience | Error]:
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
    body: CreateAdsAudienceBody,
) -> Response[AdsAudience | Error]:
    """Create a Customer Match list, recording the consent its people gave.

     Gated on `ads.manage`; audit action `ads.audience_created` (consent values only). Nothing is sent to
    the network until both consents are GRANTED, the basis is recorded and Google's Customer Match terms
    are accepted (`accept_terms`). Google accounts only; at most 50 live lists per account (`422`
    `refusal.adsconnect.audienceLimit`); names are unique among an account's live lists (`422`
    `refusal.adsconnect.audienceNameTaken`) (FIX-REFUSED). A deleted list frees its slot and its name
    (OWNERFIX-B).

    Args:
        connection_id (UUID):
        body (CreateAdsAudienceBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsAudience | Error]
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
    body: CreateAdsAudienceBody,
) -> AdsAudience | Error | None:
    """Create a Customer Match list, recording the consent its people gave.

     Gated on `ads.manage`; audit action `ads.audience_created` (consent values only). Nothing is sent to
    the network until both consents are GRANTED, the basis is recorded and Google's Customer Match terms
    are accepted (`accept_terms`). Google accounts only; at most 50 live lists per account (`422`
    `refusal.adsconnect.audienceLimit`); names are unique among an account's live lists (`422`
    `refusal.adsconnect.audienceNameTaken`) (FIX-REFUSED). A deleted list frees its slot and its name
    (OWNERFIX-B).

    Args:
        connection_id (UUID):
        body (CreateAdsAudienceBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsAudience | Error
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
    body: CreateAdsAudienceBody,
) -> Response[AdsAudience | Error]:
    """Create a Customer Match list, recording the consent its people gave.

     Gated on `ads.manage`; audit action `ads.audience_created` (consent values only). Nothing is sent to
    the network until both consents are GRANTED, the basis is recorded and Google's Customer Match terms
    are accepted (`accept_terms`). Google accounts only; at most 50 live lists per account (`422`
    `refusal.adsconnect.audienceLimit`); names are unique among an account's live lists (`422`
    `refusal.adsconnect.audienceNameTaken`) (FIX-REFUSED). A deleted list frees its slot and its name
    (OWNERFIX-B).

    Args:
        connection_id (UUID):
        body (CreateAdsAudienceBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsAudience | Error]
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
    body: CreateAdsAudienceBody,
) -> AdsAudience | Error | None:
    """Create a Customer Match list, recording the consent its people gave.

     Gated on `ads.manage`; audit action `ads.audience_created` (consent values only). Nothing is sent to
    the network until both consents are GRANTED, the basis is recorded and Google's Customer Match terms
    are accepted (`accept_terms`). Google accounts only; at most 50 live lists per account (`422`
    `refusal.adsconnect.audienceLimit`); names are unique among an account's live lists (`422`
    `refusal.adsconnect.audienceNameTaken`) (FIX-REFUSED). A deleted list frees its slot and its name
    (OWNERFIX-B).

    Args:
        connection_id (UUID):
        body (CreateAdsAudienceBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsAudience | Error
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
            body=body,
        )
    ).parsed
