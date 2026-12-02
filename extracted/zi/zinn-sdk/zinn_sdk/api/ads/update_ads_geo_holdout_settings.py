from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.update_ads_geo_holdout_settings_body import UpdateAdsGeoHoldoutSettingsBody
from ...models.update_ads_geo_holdout_settings_response_200 import UpdateAdsGeoHoldoutSettingsResponse200
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
    *,
    body: UpdateAdsGeoHoldoutSettingsBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/ads/connections/{connection_id}/geo-holdouts/settings".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | UpdateAdsGeoHoldoutSettingsResponse200 | None:
    if response.status_code == 200:
        response_200 = UpdateAdsGeoHoldoutSettingsResponse200.from_dict(response.json())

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
) -> Response[Error | UpdateAdsGeoHoldoutSettingsResponse200]:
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
    body: UpdateAdsGeoHoldoutSettingsBody,
) -> Response[Error | UpdateAdsGeoHoldoutSettingsResponse200]:
    """Store the customer's geo hold-out thresholds (za-202).

     Gated on `ads.manage`; audit action `ads.geo_holdout_settings`. `mode` suggest (propose for
    approval, the default) · auto (start without asking, never for a country in the customer's markets)
    · off. `reset: true` puts every value back to Recommended. A value outside its bounds is `422
    geoHoldoutInvalid`. A test already proposed keeps the values it was proposed with.

    Args:
        connection_id (UUID):
        body (UpdateAdsGeoHoldoutSettingsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | UpdateAdsGeoHoldoutSettingsResponse200]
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
    body: UpdateAdsGeoHoldoutSettingsBody,
) -> Error | UpdateAdsGeoHoldoutSettingsResponse200 | None:
    """Store the customer's geo hold-out thresholds (za-202).

     Gated on `ads.manage`; audit action `ads.geo_holdout_settings`. `mode` suggest (propose for
    approval, the default) · auto (start without asking, never for a country in the customer's markets)
    · off. `reset: true` puts every value back to Recommended. A value outside its bounds is `422
    geoHoldoutInvalid`. A test already proposed keeps the values it was proposed with.

    Args:
        connection_id (UUID):
        body (UpdateAdsGeoHoldoutSettingsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | UpdateAdsGeoHoldoutSettingsResponse200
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
    body: UpdateAdsGeoHoldoutSettingsBody,
) -> Response[Error | UpdateAdsGeoHoldoutSettingsResponse200]:
    """Store the customer's geo hold-out thresholds (za-202).

     Gated on `ads.manage`; audit action `ads.geo_holdout_settings`. `mode` suggest (propose for
    approval, the default) · auto (start without asking, never for a country in the customer's markets)
    · off. `reset: true` puts every value back to Recommended. A value outside its bounds is `422
    geoHoldoutInvalid`. A test already proposed keeps the values it was proposed with.

    Args:
        connection_id (UUID):
        body (UpdateAdsGeoHoldoutSettingsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | UpdateAdsGeoHoldoutSettingsResponse200]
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
    body: UpdateAdsGeoHoldoutSettingsBody,
) -> Error | UpdateAdsGeoHoldoutSettingsResponse200 | None:
    """Store the customer's geo hold-out thresholds (za-202).

     Gated on `ads.manage`; audit action `ads.geo_holdout_settings`. `mode` suggest (propose for
    approval, the default) · auto (start without asking, never for a country in the customer's markets)
    · off. `reset: true` puts every value back to Recommended. A value outside its bounds is `422
    geoHoldoutInvalid`. A test already proposed keeps the values it was proposed with.

    Args:
        connection_id (UUID):
        body (UpdateAdsGeoHoldoutSettingsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | UpdateAdsGeoHoldoutSettingsResponse200
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
            body=body,
        )
    ).parsed
