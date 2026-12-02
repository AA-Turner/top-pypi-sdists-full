from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_build import AdsBuild
from ...models.error import Error
from ...models.launch_ads_build_body import LaunchAdsBuildBody
from ...types import Response


def _get_kwargs(
    build_id: UUID,
    *,
    body: LaunchAdsBuildBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ads/builds/{build_id}/launch".format(
            build_id=quote(str(build_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> AdsBuild | Error | None:
    if response.status_code == 200:
        response_200 = AdsBuild.from_dict(response.json())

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[AdsBuild | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    build_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: LaunchAdsBuildBody,
) -> Response[AdsBuild | Error]:
    """Turn a ready plan into approve-first queued changes on one connected account.

     Gated on `ads.manage`; audit action `ads.build_launch`. Each campaign becomes ONE pending change (a
    `googleAds:mutate` request creating its budget, campaign, targeting, negatives, ad groups, keywords
    and ads), plus one for the conversion action. NOTHING is sent: every change waits in the approval
    queue (`listAdsChanges`) whatever the account's modes, and the kill switches, spend ceilings and
    good standing still decide when it is approved. Refused when the account is paused or killed, or its
    currency is not the plan's. Also refused `briefLaunched` once a brief made from this plan has queued
    a network (its budget is shared there: add Google Ads from the brief), and `offeringCeiling` when
    the whole budget would take the brief's product over its own monthly ceiling (za-290). Refused
    `planStale` when the budget or currency was edited after the plan was built: rebuild the plan first
    (its campaign budgets carry the number it was built for).

    Args:
        build_id (UUID):
        body (LaunchAdsBuildBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsBuild | Error]
    """

    kwargs = _get_kwargs(
        build_id=build_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    build_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: LaunchAdsBuildBody,
) -> AdsBuild | Error | None:
    """Turn a ready plan into approve-first queued changes on one connected account.

     Gated on `ads.manage`; audit action `ads.build_launch`. Each campaign becomes ONE pending change (a
    `googleAds:mutate` request creating its budget, campaign, targeting, negatives, ad groups, keywords
    and ads), plus one for the conversion action. NOTHING is sent: every change waits in the approval
    queue (`listAdsChanges`) whatever the account's modes, and the kill switches, spend ceilings and
    good standing still decide when it is approved. Refused when the account is paused or killed, or its
    currency is not the plan's. Also refused `briefLaunched` once a brief made from this plan has queued
    a network (its budget is shared there: add Google Ads from the brief), and `offeringCeiling` when
    the whole budget would take the brief's product over its own monthly ceiling (za-290). Refused
    `planStale` when the budget or currency was edited after the plan was built: rebuild the plan first
    (its campaign budgets carry the number it was built for).

    Args:
        build_id (UUID):
        body (LaunchAdsBuildBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsBuild | Error
    """

    return sync_detailed(
        build_id=build_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    build_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: LaunchAdsBuildBody,
) -> Response[AdsBuild | Error]:
    """Turn a ready plan into approve-first queued changes on one connected account.

     Gated on `ads.manage`; audit action `ads.build_launch`. Each campaign becomes ONE pending change (a
    `googleAds:mutate` request creating its budget, campaign, targeting, negatives, ad groups, keywords
    and ads), plus one for the conversion action. NOTHING is sent: every change waits in the approval
    queue (`listAdsChanges`) whatever the account's modes, and the kill switches, spend ceilings and
    good standing still decide when it is approved. Refused when the account is paused or killed, or its
    currency is not the plan's. Also refused `briefLaunched` once a brief made from this plan has queued
    a network (its budget is shared there: add Google Ads from the brief), and `offeringCeiling` when
    the whole budget would take the brief's product over its own monthly ceiling (za-290). Refused
    `planStale` when the budget or currency was edited after the plan was built: rebuild the plan first
    (its campaign budgets carry the number it was built for).

    Args:
        build_id (UUID):
        body (LaunchAdsBuildBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsBuild | Error]
    """

    kwargs = _get_kwargs(
        build_id=build_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    build_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: LaunchAdsBuildBody,
) -> AdsBuild | Error | None:
    """Turn a ready plan into approve-first queued changes on one connected account.

     Gated on `ads.manage`; audit action `ads.build_launch`. Each campaign becomes ONE pending change (a
    `googleAds:mutate` request creating its budget, campaign, targeting, negatives, ad groups, keywords
    and ads), plus one for the conversion action. NOTHING is sent: every change waits in the approval
    queue (`listAdsChanges`) whatever the account's modes, and the kill switches, spend ceilings and
    good standing still decide when it is approved. Refused when the account is paused or killed, or its
    currency is not the plan's. Also refused `briefLaunched` once a brief made from this plan has queued
    a network (its budget is shared there: add Google Ads from the brief), and `offeringCeiling` when
    the whole budget would take the brief's product over its own monthly ceiling (za-290). Refused
    `planStale` when the budget or currency was edited after the plan was built: rebuild the plan first
    (its campaign budgets carry the number it was built for).

    Args:
        build_id (UUID):
        body (LaunchAdsBuildBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsBuild | Error
    """

    return (
        await asyncio_detailed(
            build_id=build_id,
            client=client,
            body=body,
        )
    ).parsed
