from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_launch_brief import AdsLaunchBrief
from ...models.error import Error
from ...models.launch_ads_launch_brief_body import LaunchAdsLaunchBriefBody
from ...types import Response


def _get_kwargs(
    brief_id: UUID,
    *,
    body: LaunchAdsLaunchBriefBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ads/briefs/{brief_id}/launch".format(
            brief_id=quote(str(brief_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> AdsLaunchBrief | Error | None:
    if response.status_code == 200:
        response_200 = AdsLaunchBrief.from_dict(response.json())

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
) -> Response[AdsLaunchBrief | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    brief_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: LaunchAdsLaunchBriefBody,
) -> Response[AdsLaunchBrief | Error]:
    """Queue the named networks' plans as approve-first changes, together.

     Gated on `ads.manage`; audit action `ads.brief_launch` (za-292). All or nothing. NOTHING is sent to
    any network: every change waits in the approval queue (`listAdsChanges`) with its Undo, and the kill
    switches, spend ceilings and good standing still decide when it is approved. Refused over the plan's
    spend bracket, over the offering's own ceiling (`offeringCeiling`), or when an account is paused or
    in another currency. Refused `planStale` when the build's budget or currency was edited after its
    plan was built (rebuild it first). Each campaign is assigned to the brief's offering (source
    `launch`).

    Args:
        brief_id (UUID):
        body (LaunchAdsLaunchBriefBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsLaunchBrief | Error]
    """

    kwargs = _get_kwargs(
        brief_id=brief_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    brief_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: LaunchAdsLaunchBriefBody,
) -> AdsLaunchBrief | Error | None:
    """Queue the named networks' plans as approve-first changes, together.

     Gated on `ads.manage`; audit action `ads.brief_launch` (za-292). All or nothing. NOTHING is sent to
    any network: every change waits in the approval queue (`listAdsChanges`) with its Undo, and the kill
    switches, spend ceilings and good standing still decide when it is approved. Refused over the plan's
    spend bracket, over the offering's own ceiling (`offeringCeiling`), or when an account is paused or
    in another currency. Refused `planStale` when the build's budget or currency was edited after its
    plan was built (rebuild it first). Each campaign is assigned to the brief's offering (source
    `launch`).

    Args:
        brief_id (UUID):
        body (LaunchAdsLaunchBriefBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsLaunchBrief | Error
    """

    return sync_detailed(
        brief_id=brief_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    brief_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: LaunchAdsLaunchBriefBody,
) -> Response[AdsLaunchBrief | Error]:
    """Queue the named networks' plans as approve-first changes, together.

     Gated on `ads.manage`; audit action `ads.brief_launch` (za-292). All or nothing. NOTHING is sent to
    any network: every change waits in the approval queue (`listAdsChanges`) with its Undo, and the kill
    switches, spend ceilings and good standing still decide when it is approved. Refused over the plan's
    spend bracket, over the offering's own ceiling (`offeringCeiling`), or when an account is paused or
    in another currency. Refused `planStale` when the build's budget or currency was edited after its
    plan was built (rebuild it first). Each campaign is assigned to the brief's offering (source
    `launch`).

    Args:
        brief_id (UUID):
        body (LaunchAdsLaunchBriefBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsLaunchBrief | Error]
    """

    kwargs = _get_kwargs(
        brief_id=brief_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    brief_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: LaunchAdsLaunchBriefBody,
) -> AdsLaunchBrief | Error | None:
    """Queue the named networks' plans as approve-first changes, together.

     Gated on `ads.manage`; audit action `ads.brief_launch` (za-292). All or nothing. NOTHING is sent to
    any network: every change waits in the approval queue (`listAdsChanges`) with its Undo, and the kill
    switches, spend ceilings and good standing still decide when it is approved. Refused over the plan's
    spend bracket, over the offering's own ceiling (`offeringCeiling`), or when an account is paused or
    in another currency. Refused `planStale` when the build's budget or currency was edited after its
    plan was built (rebuild it first). Each campaign is assigned to the brief's offering (source
    `launch`).

    Args:
        brief_id (UUID):
        body (LaunchAdsLaunchBriefBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsLaunchBrief | Error
    """

    return (
        await asyncio_detailed(
            brief_id=brief_id,
            client=client,
            body=body,
        )
    ).parsed
