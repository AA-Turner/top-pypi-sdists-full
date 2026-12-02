from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_change import AdsChange
from ...models.create_ads_tiktok_change_body import CreateAdsTiktokChangeBody
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
    *,
    body: CreateAdsTiktokChangeBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ads/connections/{connection_id}/tiktok/changes".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> AdsChange | Error | None:
    if response.status_code == 202:
        response_202 = AdsChange.from_dict(response.json())

        return response_202

    if response.status_code == 400:
        response_400 = Error.from_dict(response.json())

        return response_400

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[AdsChange | Error]:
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
    body: CreateAdsTiktokChangeBody,
) -> Response[AdsChange | Error]:
    """Pause, resume, re-budget, re-bid, exclude audiences or add a negative keyword on TikTok — the click
    is the approval (TTFULL).

     Gated on `ads.manage`; audit action `ads.tiktok_change`. The object is read from TikTok first (the
    value it holds is kept as the Undo); the change is proposed and approved in one step, then sent by
    the apply workflow through the same gate as every write (kill switches, good standing, spend
    ceilings), with a 30-day Undo that puts back exactly what TikTok held. `action`: `pause` / `enable`
    (`kind` campaigns, adgroups or ads), `budget` (`kind` campaigns or adgroups, `amount_micros`), `bid`
    (an ad group, `amount_micros`), `exclude_audiences` (an ad group, `audience_ids`; needs TikTok's
    Audience management permission), `negative` (a Search Ads campaign, `text`, EXACT match). Refusals
    (`422`): `noSuchConnection`, `netScopeNotGranted` (TikTok said this grant cannot: reconnect),
    `noSuchAd`, `netNotEditable` (no budget or bid of its own, or nothing would change), `paused`,
    `killed`, `disconnected`, `notInGoodStanding`.

    Args:
        connection_id (UUID):
        body (CreateAdsTiktokChangeBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsChange | Error]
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
    body: CreateAdsTiktokChangeBody,
) -> AdsChange | Error | None:
    """Pause, resume, re-budget, re-bid, exclude audiences or add a negative keyword on TikTok — the click
    is the approval (TTFULL).

     Gated on `ads.manage`; audit action `ads.tiktok_change`. The object is read from TikTok first (the
    value it holds is kept as the Undo); the change is proposed and approved in one step, then sent by
    the apply workflow through the same gate as every write (kill switches, good standing, spend
    ceilings), with a 30-day Undo that puts back exactly what TikTok held. `action`: `pause` / `enable`
    (`kind` campaigns, adgroups or ads), `budget` (`kind` campaigns or adgroups, `amount_micros`), `bid`
    (an ad group, `amount_micros`), `exclude_audiences` (an ad group, `audience_ids`; needs TikTok's
    Audience management permission), `negative` (a Search Ads campaign, `text`, EXACT match). Refusals
    (`422`): `noSuchConnection`, `netScopeNotGranted` (TikTok said this grant cannot: reconnect),
    `noSuchAd`, `netNotEditable` (no budget or bid of its own, or nothing would change), `paused`,
    `killed`, `disconnected`, `notInGoodStanding`.

    Args:
        connection_id (UUID):
        body (CreateAdsTiktokChangeBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsChange | Error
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
    body: CreateAdsTiktokChangeBody,
) -> Response[AdsChange | Error]:
    """Pause, resume, re-budget, re-bid, exclude audiences or add a negative keyword on TikTok — the click
    is the approval (TTFULL).

     Gated on `ads.manage`; audit action `ads.tiktok_change`. The object is read from TikTok first (the
    value it holds is kept as the Undo); the change is proposed and approved in one step, then sent by
    the apply workflow through the same gate as every write (kill switches, good standing, spend
    ceilings), with a 30-day Undo that puts back exactly what TikTok held. `action`: `pause` / `enable`
    (`kind` campaigns, adgroups or ads), `budget` (`kind` campaigns or adgroups, `amount_micros`), `bid`
    (an ad group, `amount_micros`), `exclude_audiences` (an ad group, `audience_ids`; needs TikTok's
    Audience management permission), `negative` (a Search Ads campaign, `text`, EXACT match). Refusals
    (`422`): `noSuchConnection`, `netScopeNotGranted` (TikTok said this grant cannot: reconnect),
    `noSuchAd`, `netNotEditable` (no budget or bid of its own, or nothing would change), `paused`,
    `killed`, `disconnected`, `notInGoodStanding`.

    Args:
        connection_id (UUID):
        body (CreateAdsTiktokChangeBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsChange | Error]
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
    body: CreateAdsTiktokChangeBody,
) -> AdsChange | Error | None:
    """Pause, resume, re-budget, re-bid, exclude audiences or add a negative keyword on TikTok — the click
    is the approval (TTFULL).

     Gated on `ads.manage`; audit action `ads.tiktok_change`. The object is read from TikTok first (the
    value it holds is kept as the Undo); the change is proposed and approved in one step, then sent by
    the apply workflow through the same gate as every write (kill switches, good standing, spend
    ceilings), with a 30-day Undo that puts back exactly what TikTok held. `action`: `pause` / `enable`
    (`kind` campaigns, adgroups or ads), `budget` (`kind` campaigns or adgroups, `amount_micros`), `bid`
    (an ad group, `amount_micros`), `exclude_audiences` (an ad group, `audience_ids`; needs TikTok's
    Audience management permission), `negative` (a Search Ads campaign, `text`, EXACT match). Refusals
    (`422`): `noSuchConnection`, `netScopeNotGranted` (TikTok said this grant cannot: reconnect),
    `noSuchAd`, `netNotEditable` (no budget or bid of its own, or nothing would change), `paused`,
    `killed`, `disconnected`, `notInGoodStanding`.

    Args:
        connection_id (UUID):
        body (CreateAdsTiktokChangeBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsChange | Error
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
            body=body,
        )
    ).parsed
