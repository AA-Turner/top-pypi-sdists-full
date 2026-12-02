import datetime
from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_ads_shield_exclusions_response_200 import ListAdsShieldExclusionsResponse200
from ...models.list_ads_shield_exclusions_status import ListAdsShieldExclusionsStatus
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
    status: ListAdsShieldExclusionsStatus | Unset = UNSET,
    before: datetime.datetime | Unset = UNSET,
    limit: int | Unset = 50,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    json_status: str | Unset = UNSET
    if not isinstance(status, Unset):
        json_status = status.value

    params["status"] = json_status

    json_before: str | Unset = UNSET
    if not isinstance(before, Unset):
        json_before = before.isoformat()
    params["before"] = json_before

    params["limit"] = limit

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ads/shield/exclusions",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListAdsShieldExclusionsResponse200 | None:
    if response.status_code == 200:
        response_200 = ListAdsShieldExclusionsResponse200.from_dict(response.json())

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
) -> Response[Error | ListAdsShieldExclusionsResponse200]:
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
    status: ListAdsShieldExclusionsStatus | Unset = UNSET,
    before: datetime.datetime | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[Error | ListAdsShieldExclusionsResponse200]:
    """The IP, placement and audience exclusions the shield asked Google for.

     Gated on `ads.view` (docs/1006 §15, SHIELD2, IPROTATE za-59). Per campaign, the suspected sources
    ranked by measured cost are kept inside Google's 500-per-campaign IP cap (the customer's own
    exclusions count against it); at the cap the cheapest of ours (most stale on a tie) rotates out for
    a costlier newcomer, never one whose source cost money within the connection's `shield_stale_days`.
    Placements (Display / Video per campaign, Performance Max account-wide) and audience segments
    (Display / Video) with `shield_waste_min_clicks` clicks, cost and no conversion are excluded too. A
    source that converted is never excluded. Every exclusion is an ad-account change: approve-first
    unless `exclusions` is automatic, each with its own Undo (`undoAdsShieldExclusion`). Never on the
    platform's own account.

    Args:
        org_id (UUID | Unset):
        status (ListAdsShieldExclusionsStatus | Unset):
        before (datetime.datetime | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListAdsShieldExclusionsResponse200]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        status=status,
        before=before,
        limit=limit,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    status: ListAdsShieldExclusionsStatus | Unset = UNSET,
    before: datetime.datetime | Unset = UNSET,
    limit: int | Unset = 50,
) -> Error | ListAdsShieldExclusionsResponse200 | None:
    """The IP, placement and audience exclusions the shield asked Google for.

     Gated on `ads.view` (docs/1006 §15, SHIELD2, IPROTATE za-59). Per campaign, the suspected sources
    ranked by measured cost are kept inside Google's 500-per-campaign IP cap (the customer's own
    exclusions count against it); at the cap the cheapest of ours (most stale on a tie) rotates out for
    a costlier newcomer, never one whose source cost money within the connection's `shield_stale_days`.
    Placements (Display / Video per campaign, Performance Max account-wide) and audience segments
    (Display / Video) with `shield_waste_min_clicks` clicks, cost and no conversion are excluded too. A
    source that converted is never excluded. Every exclusion is an ad-account change: approve-first
    unless `exclusions` is automatic, each with its own Undo (`undoAdsShieldExclusion`). Never on the
    platform's own account.

    Args:
        org_id (UUID | Unset):
        status (ListAdsShieldExclusionsStatus | Unset):
        before (datetime.datetime | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListAdsShieldExclusionsResponse200
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
        status=status,
        before=before,
        limit=limit,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    status: ListAdsShieldExclusionsStatus | Unset = UNSET,
    before: datetime.datetime | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[Error | ListAdsShieldExclusionsResponse200]:
    """The IP, placement and audience exclusions the shield asked Google for.

     Gated on `ads.view` (docs/1006 §15, SHIELD2, IPROTATE za-59). Per campaign, the suspected sources
    ranked by measured cost are kept inside Google's 500-per-campaign IP cap (the customer's own
    exclusions count against it); at the cap the cheapest of ours (most stale on a tie) rotates out for
    a costlier newcomer, never one whose source cost money within the connection's `shield_stale_days`.
    Placements (Display / Video per campaign, Performance Max account-wide) and audience segments
    (Display / Video) with `shield_waste_min_clicks` clicks, cost and no conversion are excluded too. A
    source that converted is never excluded. Every exclusion is an ad-account change: approve-first
    unless `exclusions` is automatic, each with its own Undo (`undoAdsShieldExclusion`). Never on the
    platform's own account.

    Args:
        org_id (UUID | Unset):
        status (ListAdsShieldExclusionsStatus | Unset):
        before (datetime.datetime | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListAdsShieldExclusionsResponse200]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        status=status,
        before=before,
        limit=limit,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    status: ListAdsShieldExclusionsStatus | Unset = UNSET,
    before: datetime.datetime | Unset = UNSET,
    limit: int | Unset = 50,
) -> Error | ListAdsShieldExclusionsResponse200 | None:
    """The IP, placement and audience exclusions the shield asked Google for.

     Gated on `ads.view` (docs/1006 §15, SHIELD2, IPROTATE za-59). Per campaign, the suspected sources
    ranked by measured cost are kept inside Google's 500-per-campaign IP cap (the customer's own
    exclusions count against it); at the cap the cheapest of ours (most stale on a tie) rotates out for
    a costlier newcomer, never one whose source cost money within the connection's `shield_stale_days`.
    Placements (Display / Video per campaign, Performance Max account-wide) and audience segments
    (Display / Video) with `shield_waste_min_clicks` clicks, cost and no conversion are excluded too. A
    source that converted is never excluded. Every exclusion is an ad-account change: approve-first
    unless `exclusions` is automatic, each with its own Undo (`undoAdsShieldExclusion`). Never on the
    platform's own account.

    Args:
        org_id (UUID | Unset):
        status (ListAdsShieldExclusionsStatus | Unset):
        before (datetime.datetime | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListAdsShieldExclusionsResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
            status=status,
            before=before,
            limit=limit,
        )
    ).parsed
