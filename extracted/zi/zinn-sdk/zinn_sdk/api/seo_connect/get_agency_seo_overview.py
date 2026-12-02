from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.agency_seo_overview import AgencySeoOverview
from ...models.error import Error
from ...models.get_agency_seo_overview_status import GetAgencySeoOverviewStatus
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    org_id: UUID | Unset = UNSET,
    status: GetAgencySeoOverviewStatus | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["cursor"] = cursor

    params["limit"] = limit

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    json_status: str | Unset = UNSET
    if not isinstance(status, Unset):
        json_status = status.value

    params["status"] = json_status

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/seo/agency-overview",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AgencySeoOverview | Error | None:
    if response.status_code == 200:
        response_200 = AgencySeoOverview.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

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
) -> Response[AgencySeoOverview | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    org_id: UUID | Unset = UNSET,
    status: GetAgencySeoOverviewStatus | Unset = UNSET,
) -> Response[AgencySeoOverview | Error]:
    """Every connected Zinn® SEO site of the organization, with scores, alerts and spend.

     Zinn® SEO stage E5 (zs-422). One row per connected site (cursor-paginated, newest first): latest
    rank, site-health, AI-visibility and backlink figures, the newest index-check batch, open SEO Guard
    incidents, work held for credit, this month's credit spend against the site's cap, and the report
    client whose domains cover it. `summary` covers the whole organization: balance, 30-day forecast,
    hold, totals. ⛔ Spend is read from the credit ledger (debits less refunds), never from an audit's
    `charged_micros`, which is 0 for credit-funded runs. Needs `billing.view` (`org_id` or `X-Zinn-
    Org`).

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        status (GetAgencySeoOverviewStatus | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AgencySeoOverview | Error]
    """

    kwargs = _get_kwargs(
        cursor=cursor,
        limit=limit,
        org_id=org_id,
        status=status,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    org_id: UUID | Unset = UNSET,
    status: GetAgencySeoOverviewStatus | Unset = UNSET,
) -> AgencySeoOverview | Error | None:
    """Every connected Zinn® SEO site of the organization, with scores, alerts and spend.

     Zinn® SEO stage E5 (zs-422). One row per connected site (cursor-paginated, newest first): latest
    rank, site-health, AI-visibility and backlink figures, the newest index-check batch, open SEO Guard
    incidents, work held for credit, this month's credit spend against the site's cap, and the report
    client whose domains cover it. `summary` covers the whole organization: balance, 30-day forecast,
    hold, totals. ⛔ Spend is read from the credit ledger (debits less refunds), never from an audit's
    `charged_micros`, which is 0 for credit-funded runs. Needs `billing.view` (`org_id` or `X-Zinn-
    Org`).

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        status (GetAgencySeoOverviewStatus | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AgencySeoOverview | Error
    """

    return sync_detailed(
        client=client,
        cursor=cursor,
        limit=limit,
        org_id=org_id,
        status=status,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    org_id: UUID | Unset = UNSET,
    status: GetAgencySeoOverviewStatus | Unset = UNSET,
) -> Response[AgencySeoOverview | Error]:
    """Every connected Zinn® SEO site of the organization, with scores, alerts and spend.

     Zinn® SEO stage E5 (zs-422). One row per connected site (cursor-paginated, newest first): latest
    rank, site-health, AI-visibility and backlink figures, the newest index-check batch, open SEO Guard
    incidents, work held for credit, this month's credit spend against the site's cap, and the report
    client whose domains cover it. `summary` covers the whole organization: balance, 30-day forecast,
    hold, totals. ⛔ Spend is read from the credit ledger (debits less refunds), never from an audit's
    `charged_micros`, which is 0 for credit-funded runs. Needs `billing.view` (`org_id` or `X-Zinn-
    Org`).

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        status (GetAgencySeoOverviewStatus | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AgencySeoOverview | Error]
    """

    kwargs = _get_kwargs(
        cursor=cursor,
        limit=limit,
        org_id=org_id,
        status=status,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    org_id: UUID | Unset = UNSET,
    status: GetAgencySeoOverviewStatus | Unset = UNSET,
) -> AgencySeoOverview | Error | None:
    """Every connected Zinn® SEO site of the organization, with scores, alerts and spend.

     Zinn® SEO stage E5 (zs-422). One row per connected site (cursor-paginated, newest first): latest
    rank, site-health, AI-visibility and backlink figures, the newest index-check batch, open SEO Guard
    incidents, work held for credit, this month's credit spend against the site's cap, and the report
    client whose domains cover it. `summary` covers the whole organization: balance, 30-day forecast,
    hold, totals. ⛔ Spend is read from the credit ledger (debits less refunds), never from an audit's
    `charged_micros`, which is 0 for credit-funded runs. Needs `billing.view` (`org_id` or `X-Zinn-
    Org`).

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        status (GetAgencySeoOverviewStatus | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AgencySeoOverview | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            cursor=cursor,
            limit=limit,
            org_id=org_id,
            status=status,
        )
    ).parsed
