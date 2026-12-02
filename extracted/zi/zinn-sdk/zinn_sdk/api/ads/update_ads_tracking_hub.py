from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_tracking_hub import AdsTrackingHub
from ...models.ads_tracking_hub_update import AdsTrackingHubUpdate
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    *,
    body: AdsTrackingHubUpdate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/ads/tracking-hub",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> AdsTrackingHub | Error | None:
    if response.status_code == 200:
        response_200 = AdsTrackingHub.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AdsTrackingHub | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AdsTrackingHubUpdate,
) -> Response[AdsTrackingHub | Error]:
    """Change the hub's tag ids and conversion ids.

     Gated on `ads.manage`; audit-logged (`ads.tracking_hub_updated`). `tags` and `conversions` each
    REPLACE the stored map when present (a blank id removes it). Each tag id is checked against its
    network's format; a wrong one is a `422` (`refusal.adsconnect.trackingHub.*`) naming the field, e.g.
    `tags.ga4`. The version goes up by one and the cached script of every site tag of the organisation
    is rewritten.

    Args:
        body (AdsTrackingHubUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsTrackingHub | Error]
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
    body: AdsTrackingHubUpdate,
) -> AdsTrackingHub | Error | None:
    """Change the hub's tag ids and conversion ids.

     Gated on `ads.manage`; audit-logged (`ads.tracking_hub_updated`). `tags` and `conversions` each
    REPLACE the stored map when present (a blank id removes it). Each tag id is checked against its
    network's format; a wrong one is a `422` (`refusal.adsconnect.trackingHub.*`) naming the field, e.g.
    `tags.ga4`. The version goes up by one and the cached script of every site tag of the organisation
    is rewritten.

    Args:
        body (AdsTrackingHubUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsTrackingHub | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AdsTrackingHubUpdate,
) -> Response[AdsTrackingHub | Error]:
    """Change the hub's tag ids and conversion ids.

     Gated on `ads.manage`; audit-logged (`ads.tracking_hub_updated`). `tags` and `conversions` each
    REPLACE the stored map when present (a blank id removes it). Each tag id is checked against its
    network's format; a wrong one is a `422` (`refusal.adsconnect.trackingHub.*`) naming the field, e.g.
    `tags.ga4`. The version goes up by one and the cached script of every site tag of the organisation
    is rewritten.

    Args:
        body (AdsTrackingHubUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsTrackingHub | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: AdsTrackingHubUpdate,
) -> AdsTrackingHub | Error | None:
    """Change the hub's tag ids and conversion ids.

     Gated on `ads.manage`; audit-logged (`ads.tracking_hub_updated`). `tags` and `conversions` each
    REPLACE the stored map when present (a blank id removes it). Each tag id is checked against its
    network's format; a wrong one is a `422` (`refusal.adsconnect.trackingHub.*`) naming the field, e.g.
    `tags.ga4`. The version goes up by one and the cached script of every site tag of the organisation
    is rewritten.

    Args:
        body (AdsTrackingHubUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsTrackingHub | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
