import datetime
from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_ads_report_rows_response_200 import ListAdsReportRowsResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
    start: datetime.date,
    end: datetime.date,
    offset: int | Unset = 0,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    json_start = start.isoformat()
    params["start"] = json_start

    json_end = end.isoformat()
    params["end"] = json_end

    params["offset"] = offset

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ads/report/rows",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListAdsReportRowsResponse200 | None:
    if response.status_code == 200:
        response_200 = ListAdsReportRowsResponse200.from_dict(response.json())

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
) -> Response[Error | ListAdsReportRowsResponse200]:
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
    start: datetime.date,
    end: datetime.date,
    offset: int | Unset = 0,
) -> Response[Error | ListAdsReportRowsResponse200]:
    """Daily campaign rows for Looker Studio (za-200).

     Gated on `ads.view`. One row per day, ad account and campaign over `start`..`end` (inclusive, at
    most 400 days) for the organisations the caller may view; `org_id` narrows to that organisation and
    its clients. Built for the Zinn® Ads Looker Studio community connector, which authenticates with an
    API key minted on ONE client organisation with only the `ads.view` scope, so the key reads that
    client and nothing else. Spend and value are integer micros of the account currency (`currency` on
    every row); conversions are thousandths. Paged: follow `next_offset` until it is `null`. Stored rows
    only - never a network call in the request.

    Args:
        org_id (UUID | Unset):
        start (datetime.date):
        end (datetime.date):
        offset (int | Unset):  Default: 0.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListAdsReportRowsResponse200]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        start=start,
        end=end,
        offset=offset,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    start: datetime.date,
    end: datetime.date,
    offset: int | Unset = 0,
) -> Error | ListAdsReportRowsResponse200 | None:
    """Daily campaign rows for Looker Studio (za-200).

     Gated on `ads.view`. One row per day, ad account and campaign over `start`..`end` (inclusive, at
    most 400 days) for the organisations the caller may view; `org_id` narrows to that organisation and
    its clients. Built for the Zinn® Ads Looker Studio community connector, which authenticates with an
    API key minted on ONE client organisation with only the `ads.view` scope, so the key reads that
    client and nothing else. Spend and value are integer micros of the account currency (`currency` on
    every row); conversions are thousandths. Paged: follow `next_offset` until it is `null`. Stored rows
    only - never a network call in the request.

    Args:
        org_id (UUID | Unset):
        start (datetime.date):
        end (datetime.date):
        offset (int | Unset):  Default: 0.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListAdsReportRowsResponse200
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
        start=start,
        end=end,
        offset=offset,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    start: datetime.date,
    end: datetime.date,
    offset: int | Unset = 0,
) -> Response[Error | ListAdsReportRowsResponse200]:
    """Daily campaign rows for Looker Studio (za-200).

     Gated on `ads.view`. One row per day, ad account and campaign over `start`..`end` (inclusive, at
    most 400 days) for the organisations the caller may view; `org_id` narrows to that organisation and
    its clients. Built for the Zinn® Ads Looker Studio community connector, which authenticates with an
    API key minted on ONE client organisation with only the `ads.view` scope, so the key reads that
    client and nothing else. Spend and value are integer micros of the account currency (`currency` on
    every row); conversions are thousandths. Paged: follow `next_offset` until it is `null`. Stored rows
    only - never a network call in the request.

    Args:
        org_id (UUID | Unset):
        start (datetime.date):
        end (datetime.date):
        offset (int | Unset):  Default: 0.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListAdsReportRowsResponse200]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        start=start,
        end=end,
        offset=offset,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    start: datetime.date,
    end: datetime.date,
    offset: int | Unset = 0,
) -> Error | ListAdsReportRowsResponse200 | None:
    """Daily campaign rows for Looker Studio (za-200).

     Gated on `ads.view`. One row per day, ad account and campaign over `start`..`end` (inclusive, at
    most 400 days) for the organisations the caller may view; `org_id` narrows to that organisation and
    its clients. Built for the Zinn® Ads Looker Studio community connector, which authenticates with an
    API key minted on ONE client organisation with only the `ads.view` scope, so the key reads that
    client and nothing else. Spend and value are integer micros of the account currency (`currency` on
    every row); conversions are thousandths. Paged: follow `next_offset` until it is `null`. Stored rows
    only - never a network call in the request.

    Args:
        org_id (UUID | Unset):
        start (datetime.date):
        end (datetime.date):
        offset (int | Unset):  Default: 0.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListAdsReportRowsResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
            start=start,
            end=end,
            offset=offset,
        )
    ).parsed
