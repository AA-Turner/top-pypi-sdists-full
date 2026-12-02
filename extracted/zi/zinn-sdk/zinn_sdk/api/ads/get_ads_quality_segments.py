from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.get_ads_quality_segments_response_200 import GetAdsQualitySegmentsResponse200
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ads/connections/{connection_id}/quality-segments".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | GetAdsQualitySegmentsResponse200 | None:
    if response.status_code == 200:
        response_200 = GetAdsQualitySegmentsResponse200.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | GetAdsQualitySegmentsResponse200]:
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
) -> Response[Error | GetAdsQualitySegmentsResponse200]:
    """Sign-ups, activations and sales per keyword, search term, country and device (za-156).

     Gated on `ads.view`. The latest reading the connection's daily audit stored (docs/1006 §91) — never
    a network call in the request. Each segment's funnel comes from the account's conversion actions put
    on the signal ladder (stage 1 sign-up, 2 activation, 3 sale; `activated` is the larger of 2 and 3).
    `verdict`: `learning` (under the minimum sign-ups, or the account is blind — `state`
    `noActivationSignal` while it has fewer than `min_account_activations` activations), `ok`, `low`
    (activation rate under `cut_ratio_pct` percent of the account's), `never` (the minimum sign-ups and
    no activation). What was proposed (`action` `pause` / `bidDown` / `negative`, `outcome` `queued` /
    `applied` / `held` with the collision guard's reasons) waits in the change queue. Every threshold is
    the customer's own (`value`, `null` = following `recommended`). `reading` is `null` before the first
    audit.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetAdsQualitySegmentsResponse200]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | GetAdsQualitySegmentsResponse200 | None:
    """Sign-ups, activations and sales per keyword, search term, country and device (za-156).

     Gated on `ads.view`. The latest reading the connection's daily audit stored (docs/1006 §91) — never
    a network call in the request. Each segment's funnel comes from the account's conversion actions put
    on the signal ladder (stage 1 sign-up, 2 activation, 3 sale; `activated` is the larger of 2 and 3).
    `verdict`: `learning` (under the minimum sign-ups, or the account is blind — `state`
    `noActivationSignal` while it has fewer than `min_account_activations` activations), `ok`, `low`
    (activation rate under `cut_ratio_pct` percent of the account's), `never` (the minimum sign-ups and
    no activation). What was proposed (`action` `pause` / `bidDown` / `negative`, `outcome` `queued` /
    `applied` / `held` with the collision guard's reasons) waits in the change queue. Every threshold is
    the customer's own (`value`, `null` = following `recommended`). `reading` is `null` before the first
    audit.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetAdsQualitySegmentsResponse200
    """

    return sync_detailed(
        connection_id=connection_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | GetAdsQualitySegmentsResponse200]:
    """Sign-ups, activations and sales per keyword, search term, country and device (za-156).

     Gated on `ads.view`. The latest reading the connection's daily audit stored (docs/1006 §91) — never
    a network call in the request. Each segment's funnel comes from the account's conversion actions put
    on the signal ladder (stage 1 sign-up, 2 activation, 3 sale; `activated` is the larger of 2 and 3).
    `verdict`: `learning` (under the minimum sign-ups, or the account is blind — `state`
    `noActivationSignal` while it has fewer than `min_account_activations` activations), `ok`, `low`
    (activation rate under `cut_ratio_pct` percent of the account's), `never` (the minimum sign-ups and
    no activation). What was proposed (`action` `pause` / `bidDown` / `negative`, `outcome` `queued` /
    `applied` / `held` with the collision guard's reasons) waits in the change queue. Every threshold is
    the customer's own (`value`, `null` = following `recommended`). `reading` is `null` before the first
    audit.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetAdsQualitySegmentsResponse200]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | GetAdsQualitySegmentsResponse200 | None:
    """Sign-ups, activations and sales per keyword, search term, country and device (za-156).

     Gated on `ads.view`. The latest reading the connection's daily audit stored (docs/1006 §91) — never
    a network call in the request. Each segment's funnel comes from the account's conversion actions put
    on the signal ladder (stage 1 sign-up, 2 activation, 3 sale; `activated` is the larger of 2 and 3).
    `verdict`: `learning` (under the minimum sign-ups, or the account is blind — `state`
    `noActivationSignal` while it has fewer than `min_account_activations` activations), `ok`, `low`
    (activation rate under `cut_ratio_pct` percent of the account's), `never` (the minimum sign-ups and
    no activation). What was proposed (`action` `pause` / `bidDown` / `negative`, `outcome` `queued` /
    `applied` / `held` with the collision guard's reasons) waits in the change queue. Every threshold is
    the customer's own (`value`, `null` = following `recommended`). `reading` is `null` before the first
    audit.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetAdsQualitySegmentsResponse200
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
        )
    ).parsed
