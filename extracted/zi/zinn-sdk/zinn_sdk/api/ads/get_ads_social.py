from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_social import AdsSocial
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ads/social",
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> AdsSocial | Error | None:
    if response.status_code == 200:
        response_200 = AdsSocial.from_dict(response.json())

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[AdsSocial | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[AdsSocial | Error]:
    """The social-network autopilot on this org's X, Meta and TikTok accounts.

     Gated on `ads.view`. Read from our own rows (no network call). Per X and Meta account: `levers` says
    what the autopilot judges there (`audiences` and `creatives` are judged by the scheduled audit; Meta
    `placements` by the placement guard and `budgets` by the cross-network budget, `elsewhere` with the
    screen in `where`; X offers no placement change on a running line item, `not_offered`). `review` is
    the latest audit: audiences (X line items, Meta ad sets) and creatives (X promoted Tweets, Meta ads)
    judged, the spend found wasted (`waste_micros`, micros of the account currency: spend with no
    conversion), what was proposed or applied and `findings` (at most 50). A creative is stopped only
    while its audience keeps another creative that is not waste. `needs_permission` means Meta has not
    granted Zinn® Ads `ads_management` (Pinterest: `ads:write`, PINFULL), or (TTFULL) TikTok answered
    that this grant cannot write (measured, `vendor_grants.writes` false): judged, nothing proposed.
    TikTok and Pinterest audiences are ad groups and their creatives are ads (Pinterest: promoted Pins),
    and only SERVING ones are judged. `pending` counts the pauses waiting for a person (docs/1006 §121,
    za-55).

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsSocial | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> AdsSocial | Error | None:
    """The social-network autopilot on this org's X, Meta and TikTok accounts.

     Gated on `ads.view`. Read from our own rows (no network call). Per X and Meta account: `levers` says
    what the autopilot judges there (`audiences` and `creatives` are judged by the scheduled audit; Meta
    `placements` by the placement guard and `budgets` by the cross-network budget, `elsewhere` with the
    screen in `where`; X offers no placement change on a running line item, `not_offered`). `review` is
    the latest audit: audiences (X line items, Meta ad sets) and creatives (X promoted Tweets, Meta ads)
    judged, the spend found wasted (`waste_micros`, micros of the account currency: spend with no
    conversion), what was proposed or applied and `findings` (at most 50). A creative is stopped only
    while its audience keeps another creative that is not waste. `needs_permission` means Meta has not
    granted Zinn® Ads `ads_management` (Pinterest: `ads:write`, PINFULL), or (TTFULL) TikTok answered
    that this grant cannot write (measured, `vendor_grants.writes` false): judged, nothing proposed.
    TikTok and Pinterest audiences are ad groups and their creatives are ads (Pinterest: promoted Pins),
    and only SERVING ones are judged. `pending` counts the pauses waiting for a person (docs/1006 §121,
    za-55).

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsSocial | Error
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[AdsSocial | Error]:
    """The social-network autopilot on this org's X, Meta and TikTok accounts.

     Gated on `ads.view`. Read from our own rows (no network call). Per X and Meta account: `levers` says
    what the autopilot judges there (`audiences` and `creatives` are judged by the scheduled audit; Meta
    `placements` by the placement guard and `budgets` by the cross-network budget, `elsewhere` with the
    screen in `where`; X offers no placement change on a running line item, `not_offered`). `review` is
    the latest audit: audiences (X line items, Meta ad sets) and creatives (X promoted Tweets, Meta ads)
    judged, the spend found wasted (`waste_micros`, micros of the account currency: spend with no
    conversion), what was proposed or applied and `findings` (at most 50). A creative is stopped only
    while its audience keeps another creative that is not waste. `needs_permission` means Meta has not
    granted Zinn® Ads `ads_management` (Pinterest: `ads:write`, PINFULL), or (TTFULL) TikTok answered
    that this grant cannot write (measured, `vendor_grants.writes` false): judged, nothing proposed.
    TikTok and Pinterest audiences are ad groups and their creatives are ads (Pinterest: promoted Pins),
    and only SERVING ones are judged. `pending` counts the pauses waiting for a person (docs/1006 §121,
    za-55).

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsSocial | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> AdsSocial | Error | None:
    """The social-network autopilot on this org's X, Meta and TikTok accounts.

     Gated on `ads.view`. Read from our own rows (no network call). Per X and Meta account: `levers` says
    what the autopilot judges there (`audiences` and `creatives` are judged by the scheduled audit; Meta
    `placements` by the placement guard and `budgets` by the cross-network budget, `elsewhere` with the
    screen in `where`; X offers no placement change on a running line item, `not_offered`). `review` is
    the latest audit: audiences (X line items, Meta ad sets) and creatives (X promoted Tweets, Meta ads)
    judged, the spend found wasted (`waste_micros`, micros of the account currency: spend with no
    conversion), what was proposed or applied and `findings` (at most 50). A creative is stopped only
    while its audience keeps another creative that is not waste. `needs_permission` means Meta has not
    granted Zinn® Ads `ads_management` (Pinterest: `ads:write`, PINFULL), or (TTFULL) TikTok answered
    that this grant cannot write (measured, `vendor_grants.writes` false): judged, nothing proposed.
    TikTok and Pinterest audiences are ad groups and their creatives are ads (Pinterest: promoted Pins),
    and only SERVING ones are judged. `pending` counts the pauses waiting for a person (docs/1006 §121,
    za-55).

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsSocial | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
        )
    ).parsed
