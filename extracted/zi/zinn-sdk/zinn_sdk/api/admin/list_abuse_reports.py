from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.abuse_category import AbuseCategory
from ...models.error import Error
from ...models.list_abuse_reports_overdue import ListAbuseReportsOverdue
from ...models.list_abuse_reports_response_200 import ListAbuseReportsResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    state: str | Unset = UNSET,
    provider: str | Unset = UNSET,
    category: AbuseCategory | Unset = UNSET,
    site: UUID | Unset = UNSET,
    overdue: ListAbuseReportsOverdue | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["state"] = state

    params["provider"] = provider

    json_category: str | Unset = UNSET
    if not isinstance(category, Unset):
        json_category = category.value

    params["category"] = json_category

    json_site: str | Unset = UNSET
    if not isinstance(site, Unset):
        json_site = str(site)
    params["site"] = json_site

    json_overdue: str | Unset = UNSET
    if not isinstance(overdue, Unset):
        json_overdue = overdue.value

    params["overdue"] = json_overdue

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/abuse-reports",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListAbuseReportsResponse200 | None:
    if response.status_code == 200:
        response_200 = ListAbuseReportsResponse200.from_dict(response.json())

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
) -> Response[Error | ListAbuseReportsResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    state: str | Unset = UNSET,
    provider: str | Unset = UNSET,
    category: AbuseCategory | Unset = UNSET,
    site: UUID | Unset = UNSET,
    overdue: ListAbuseReportsOverdue | Unset = UNSET,
) -> Response[Error | ListAbuseReportsResponse200]:
    """The abuse queue (staff, cross-tenant).

     Provider abuse complaints about our sites, soonest deadline first. Defaults to `state=open` — a
    queue that opens showing every report ever filed is a report, not a queue. Requires staff +
    `abuse.view`. The list payload deliberately EXCLUDES the complainant's raw text: it carries their
    name, email and address, and this is the payload an operator renders all day. Read it from the
    detail endpoint when adjudicating.

    Args:
        state (str | Unset):
        provider (str | Unset):
        category (AbuseCategory | Unset): What the provider says the site did. Deliberately coarse
            — a provider's own taxonomy is theirs and changes without notice, so adapters normalise
            into these and keep the vendor's raw label alongside in `reporter_category`.
        site (UUID | Unset):
        overdue (ListAbuseReportsOverdue | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListAbuseReportsResponse200]
    """

    kwargs = _get_kwargs(
        state=state,
        provider=provider,
        category=category,
        site=site,
        overdue=overdue,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    state: str | Unset = UNSET,
    provider: str | Unset = UNSET,
    category: AbuseCategory | Unset = UNSET,
    site: UUID | Unset = UNSET,
    overdue: ListAbuseReportsOverdue | Unset = UNSET,
) -> Error | ListAbuseReportsResponse200 | None:
    """The abuse queue (staff, cross-tenant).

     Provider abuse complaints about our sites, soonest deadline first. Defaults to `state=open` — a
    queue that opens showing every report ever filed is a report, not a queue. Requires staff +
    `abuse.view`. The list payload deliberately EXCLUDES the complainant's raw text: it carries their
    name, email and address, and this is the payload an operator renders all day. Read it from the
    detail endpoint when adjudicating.

    Args:
        state (str | Unset):
        provider (str | Unset):
        category (AbuseCategory | Unset): What the provider says the site did. Deliberately coarse
            — a provider's own taxonomy is theirs and changes without notice, so adapters normalise
            into these and keep the vendor's raw label alongside in `reporter_category`.
        site (UUID | Unset):
        overdue (ListAbuseReportsOverdue | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListAbuseReportsResponse200
    """

    return sync_detailed(
        client=client,
        state=state,
        provider=provider,
        category=category,
        site=site,
        overdue=overdue,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    state: str | Unset = UNSET,
    provider: str | Unset = UNSET,
    category: AbuseCategory | Unset = UNSET,
    site: UUID | Unset = UNSET,
    overdue: ListAbuseReportsOverdue | Unset = UNSET,
) -> Response[Error | ListAbuseReportsResponse200]:
    """The abuse queue (staff, cross-tenant).

     Provider abuse complaints about our sites, soonest deadline first. Defaults to `state=open` — a
    queue that opens showing every report ever filed is a report, not a queue. Requires staff +
    `abuse.view`. The list payload deliberately EXCLUDES the complainant's raw text: it carries their
    name, email and address, and this is the payload an operator renders all day. Read it from the
    detail endpoint when adjudicating.

    Args:
        state (str | Unset):
        provider (str | Unset):
        category (AbuseCategory | Unset): What the provider says the site did. Deliberately coarse
            — a provider's own taxonomy is theirs and changes without notice, so adapters normalise
            into these and keep the vendor's raw label alongside in `reporter_category`.
        site (UUID | Unset):
        overdue (ListAbuseReportsOverdue | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListAbuseReportsResponse200]
    """

    kwargs = _get_kwargs(
        state=state,
        provider=provider,
        category=category,
        site=site,
        overdue=overdue,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    state: str | Unset = UNSET,
    provider: str | Unset = UNSET,
    category: AbuseCategory | Unset = UNSET,
    site: UUID | Unset = UNSET,
    overdue: ListAbuseReportsOverdue | Unset = UNSET,
) -> Error | ListAbuseReportsResponse200 | None:
    """The abuse queue (staff, cross-tenant).

     Provider abuse complaints about our sites, soonest deadline first. Defaults to `state=open` — a
    queue that opens showing every report ever filed is a report, not a queue. Requires staff +
    `abuse.view`. The list payload deliberately EXCLUDES the complainant's raw text: it carries their
    name, email and address, and this is the payload an operator renders all day. Read it from the
    detail endpoint when adjudicating.

    Args:
        state (str | Unset):
        provider (str | Unset):
        category (AbuseCategory | Unset): What the provider says the site did. Deliberately coarse
            — a provider's own taxonomy is theirs and changes without notice, so adapters normalise
            into these and keep the vendor's raw label alongside in `reporter_category`.
        site (UUID | Unset):
        overdue (ListAbuseReportsOverdue | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListAbuseReportsResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            state=state,
            provider=provider,
            category=category,
            site=site,
            overdue=overdue,
        )
    ).parsed
