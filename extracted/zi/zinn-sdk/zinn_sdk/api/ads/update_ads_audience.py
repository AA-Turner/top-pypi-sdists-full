from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_audience import AdsAudience
from ...models.error import Error
from ...models.update_ads_audience_body import UpdateAdsAudienceBody
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
    audience_id: UUID,
    *,
    body: UpdateAdsAudienceBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/ads/connections/{connection_id}/audiences/{audience_id}".format(
            connection_id=quote(str(connection_id), safe=""),
            audience_id=quote(str(audience_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> AdsAudience | Error | None:
    if response.status_code == 200:
        response_200 = AdsAudience.from_dict(response.json())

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[AdsAudience | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    connection_id: UUID,
    audience_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: UpdateAdsAudienceBody,
) -> Response[AdsAudience | Error]:
    """Rename a Customer Match list or change its recorded consent and terms.

     Gated on `ads.manage`; audit action `ads.audience_updated`. Any consent change is re-stamped with
    who made it and when. Renaming a live list onto another live list's name is a `422`
    `refusal.adsconnect.audienceNameTaken` (OWNERFIX-B).

    Args:
        connection_id (UUID):
        audience_id (UUID):
        body (UpdateAdsAudienceBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsAudience | Error]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        audience_id=audience_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    connection_id: UUID,
    audience_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: UpdateAdsAudienceBody,
) -> AdsAudience | Error | None:
    """Rename a Customer Match list or change its recorded consent and terms.

     Gated on `ads.manage`; audit action `ads.audience_updated`. Any consent change is re-stamped with
    who made it and when. Renaming a live list onto another live list's name is a `422`
    `refusal.adsconnect.audienceNameTaken` (OWNERFIX-B).

    Args:
        connection_id (UUID):
        audience_id (UUID):
        body (UpdateAdsAudienceBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsAudience | Error
    """

    return sync_detailed(
        connection_id=connection_id,
        audience_id=audience_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    audience_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: UpdateAdsAudienceBody,
) -> Response[AdsAudience | Error]:
    """Rename a Customer Match list or change its recorded consent and terms.

     Gated on `ads.manage`; audit action `ads.audience_updated`. Any consent change is re-stamped with
    who made it and when. Renaming a live list onto another live list's name is a `422`
    `refusal.adsconnect.audienceNameTaken` (OWNERFIX-B).

    Args:
        connection_id (UUID):
        audience_id (UUID):
        body (UpdateAdsAudienceBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsAudience | Error]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        audience_id=audience_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    connection_id: UUID,
    audience_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: UpdateAdsAudienceBody,
) -> AdsAudience | Error | None:
    """Rename a Customer Match list or change its recorded consent and terms.

     Gated on `ads.manage`; audit action `ads.audience_updated`. Any consent change is re-stamped with
    who made it and when. Renaming a live list onto another live list's name is a `422`
    `refusal.adsconnect.audienceNameTaken` (OWNERFIX-B).

    Args:
        connection_id (UUID):
        audience_id (UUID):
        body (UpdateAdsAudienceBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsAudience | Error
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            audience_id=audience_id,
            client=client,
            body=body,
        )
    ).parsed
