from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_launch_brief import AdsLaunchBrief
from ...models.error import Error
from ...models.unlaunch_ads_launch_brief_body import UnlaunchAdsLaunchBriefBody
from ...types import UNSET, Response, Unset


def _get_kwargs(
    brief_id: UUID,
    *,
    body: UnlaunchAdsLaunchBriefBody | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ads/briefs/{brief_id}/unlaunch".format(
            brief_id=quote(str(brief_id), safe=""),
        ),
    }

    if not isinstance(body, Unset):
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
    body: UnlaunchAdsLaunchBriefBody | Unset = UNSET,
) -> Response[AdsLaunchBrief | Error]:
    """Unlaunch a brief - pause everything it launched, approve-first, deleting nothing.

     Gated on `ads.manage`; audit action `ads.brief_unlaunch` (za-317, owner ruling 2026-11-04). Every
    launch change still pending is rejected (nothing was sent for it); every campaign a launch change
    created gets a PAUSE change in the approval queue (`listAdsChanges`) on its own network (Google,
    Microsoft, X), which a person approves. An Unlaunch pause cannot be undone from Zinn® Ads. Once
    every item is paused or gone the brief is `done`: its plans become `paused`, the offering stops
    counting it against its ceiling, and its currency can change. Calling again moves it on and re-
    proposes a pause a person rejected or the network refused. An unlaunched brief is never launched
    again (`unlaunched`); make a new brief. Refused `notLaunched` when nothing was launched and
    `unlaunchDone` once done.

    Args:
        brief_id (UUID):
        body (UnlaunchAdsLaunchBriefBody | Unset):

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
    body: UnlaunchAdsLaunchBriefBody | Unset = UNSET,
) -> AdsLaunchBrief | Error | None:
    """Unlaunch a brief - pause everything it launched, approve-first, deleting nothing.

     Gated on `ads.manage`; audit action `ads.brief_unlaunch` (za-317, owner ruling 2026-11-04). Every
    launch change still pending is rejected (nothing was sent for it); every campaign a launch change
    created gets a PAUSE change in the approval queue (`listAdsChanges`) on its own network (Google,
    Microsoft, X), which a person approves. An Unlaunch pause cannot be undone from Zinn® Ads. Once
    every item is paused or gone the brief is `done`: its plans become `paused`, the offering stops
    counting it against its ceiling, and its currency can change. Calling again moves it on and re-
    proposes a pause a person rejected or the network refused. An unlaunched brief is never launched
    again (`unlaunched`); make a new brief. Refused `notLaunched` when nothing was launched and
    `unlaunchDone` once done.

    Args:
        brief_id (UUID):
        body (UnlaunchAdsLaunchBriefBody | Unset):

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
    body: UnlaunchAdsLaunchBriefBody | Unset = UNSET,
) -> Response[AdsLaunchBrief | Error]:
    """Unlaunch a brief - pause everything it launched, approve-first, deleting nothing.

     Gated on `ads.manage`; audit action `ads.brief_unlaunch` (za-317, owner ruling 2026-11-04). Every
    launch change still pending is rejected (nothing was sent for it); every campaign a launch change
    created gets a PAUSE change in the approval queue (`listAdsChanges`) on its own network (Google,
    Microsoft, X), which a person approves. An Unlaunch pause cannot be undone from Zinn® Ads. Once
    every item is paused or gone the brief is `done`: its plans become `paused`, the offering stops
    counting it against its ceiling, and its currency can change. Calling again moves it on and re-
    proposes a pause a person rejected or the network refused. An unlaunched brief is never launched
    again (`unlaunched`); make a new brief. Refused `notLaunched` when nothing was launched and
    `unlaunchDone` once done.

    Args:
        brief_id (UUID):
        body (UnlaunchAdsLaunchBriefBody | Unset):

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
    body: UnlaunchAdsLaunchBriefBody | Unset = UNSET,
) -> AdsLaunchBrief | Error | None:
    """Unlaunch a brief - pause everything it launched, approve-first, deleting nothing.

     Gated on `ads.manage`; audit action `ads.brief_unlaunch` (za-317, owner ruling 2026-11-04). Every
    launch change still pending is rejected (nothing was sent for it); every campaign a launch change
    created gets a PAUSE change in the approval queue (`listAdsChanges`) on its own network (Google,
    Microsoft, X), which a person approves. An Unlaunch pause cannot be undone from Zinn® Ads. Once
    every item is paused or gone the brief is `done`: its plans become `paused`, the offering stops
    counting it against its ceiling, and its currency can change. Calling again moves it on and re-
    proposes a pause a person rejected or the network refused. An unlaunched brief is never launched
    again (`unlaunched`); make a new brief. Refused `notLaunched` when nothing was launched and
    `unlaunchDone` once done.

    Args:
        brief_id (UUID):
        body (UnlaunchAdsLaunchBriefBody | Unset):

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
