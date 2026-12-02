from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_audience_crm_feed_put import AdsAudienceCrmFeedPut
from ...models.error import Error
from ...models.set_ads_audience_crm_feed_response_200 import SetAdsAudienceCrmFeedResponse200
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
    audience_id: UUID,
    *,
    body: AdsAudienceCrmFeedPut,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/ads/connections/{connection_id}/audiences/{audience_id}/crm-feed".format(
            connection_id=quote(str(connection_id), safe=""),
            audience_id=quote(str(audience_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SetAdsAudienceCrmFeedResponse200 | None:
    if response.status_code == 200:
        response_200 = SetAdsAudienceCrmFeedResponse200.from_dict(response.json())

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
) -> Response[Error | SetAdsAudienceCrmFeedResponse200]:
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
    body: AdsAudienceCrmFeedPut,
) -> Response[Error | SetAdsAudienceCrmFeedResponse200]:
    """Fill a Customer Match list automatically from one of your CRM sources.

     za-95 (docs/1006 §72a). Gated on `ads.manage`; audit action `ads.audience_crm_feed_set` (counts and
    the attestation, never a person). Any change to the attestation re-stamps who and when; withdrawing
    either consent removes everyone at the next sync; changing the stages or the source re-reads the CRM
    from the start. Refusals: `audienceHasUploads` (the list holds uploaded people), `crmFeedBadSource`,
    `crmFeedBadStages`, `audienceDeleted`, `disconnected`.

    Args:
        connection_id (UUID):
        audience_id (UUID):
        body (AdsAudienceCrmFeedPut):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SetAdsAudienceCrmFeedResponse200]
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
    body: AdsAudienceCrmFeedPut,
) -> Error | SetAdsAudienceCrmFeedResponse200 | None:
    """Fill a Customer Match list automatically from one of your CRM sources.

     za-95 (docs/1006 §72a). Gated on `ads.manage`; audit action `ads.audience_crm_feed_set` (counts and
    the attestation, never a person). Any change to the attestation re-stamps who and when; withdrawing
    either consent removes everyone at the next sync; changing the stages or the source re-reads the CRM
    from the start. Refusals: `audienceHasUploads` (the list holds uploaded people), `crmFeedBadSource`,
    `crmFeedBadStages`, `audienceDeleted`, `disconnected`.

    Args:
        connection_id (UUID):
        audience_id (UUID):
        body (AdsAudienceCrmFeedPut):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SetAdsAudienceCrmFeedResponse200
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
    body: AdsAudienceCrmFeedPut,
) -> Response[Error | SetAdsAudienceCrmFeedResponse200]:
    """Fill a Customer Match list automatically from one of your CRM sources.

     za-95 (docs/1006 §72a). Gated on `ads.manage`; audit action `ads.audience_crm_feed_set` (counts and
    the attestation, never a person). Any change to the attestation re-stamps who and when; withdrawing
    either consent removes everyone at the next sync; changing the stages or the source re-reads the CRM
    from the start. Refusals: `audienceHasUploads` (the list holds uploaded people), `crmFeedBadSource`,
    `crmFeedBadStages`, `audienceDeleted`, `disconnected`.

    Args:
        connection_id (UUID):
        audience_id (UUID):
        body (AdsAudienceCrmFeedPut):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SetAdsAudienceCrmFeedResponse200]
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
    body: AdsAudienceCrmFeedPut,
) -> Error | SetAdsAudienceCrmFeedResponse200 | None:
    """Fill a Customer Match list automatically from one of your CRM sources.

     za-95 (docs/1006 §72a). Gated on `ads.manage`; audit action `ads.audience_crm_feed_set` (counts and
    the attestation, never a person). Any change to the attestation re-stamps who and when; withdrawing
    either consent removes everyone at the next sync; changing the stages or the source re-reads the CRM
    from the start. Refusals: `audienceHasUploads` (the list holds uploaded people), `crmFeedBadSource`,
    `crmFeedBadStages`, `audienceDeleted`, `disconnected`.

    Args:
        connection_id (UUID):
        audience_id (UUID):
        body (AdsAudienceCrmFeedPut):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SetAdsAudienceCrmFeedResponse200
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            audience_id=audience_id,
            client=client,
            body=body,
        )
    ).parsed
