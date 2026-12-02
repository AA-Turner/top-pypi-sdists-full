from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_affecting_status_incidents_response_200 import ListAffectingStatusIncidentsResponse200
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/status/affecting",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListAffectingStatusIncidentsResponse200 | None:
    if response.status_code == 200:
        response_200 = ListAffectingStatusIncidentsResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ListAffectingStatusIncidentsResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ListAffectingStatusIncidentsResponse200]:
    """Open status incidents that affect the caller's own services.

     ⚖️ Owner, 2026-08-24: *"when the ai things check sites and people submit tickets and things, does it
    count for outages and like tell them this is caused by x outage and we are working on it already no
    need to submit a ticket type of thing and link them to status to follow for updates when it's
    resolved."*

    ⭐ Deliberately CHEAP and separate from `POST /v1/tickets/deflect`, which runs live DNS-backed probes
    and is therefore behind a button. The requirement is that an open incident is surfaced BEFORE the
    customer writes anything, so this must be able to load with the page: it reads two indexed tables
    and makes no network call.

    ⭐ The same read backs the AI assistant's refusal panel and the MCP server, so all three surfaces
    answer from one implementation rather than three that drift.

    ⛔ Relevance is a real test. A maintenance window is returned only while it is OPEN and only when it
    touches a region this organisation actually has a site in. Telling a customer a known outage
    explains them when it does not is worse than saying nothing.

    ⛔ The organisation comes from the caller's own scope; there is no `org_id` parameter. An attacker-
    chosen one would be a cross-tenant read of another tenant's placement footprint.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListAffectingStatusIncidentsResponse200]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | ListAffectingStatusIncidentsResponse200 | None:
    """Open status incidents that affect the caller's own services.

     ⚖️ Owner, 2026-08-24: *"when the ai things check sites and people submit tickets and things, does it
    count for outages and like tell them this is caused by x outage and we are working on it already no
    need to submit a ticket type of thing and link them to status to follow for updates when it's
    resolved."*

    ⭐ Deliberately CHEAP and separate from `POST /v1/tickets/deflect`, which runs live DNS-backed probes
    and is therefore behind a button. The requirement is that an open incident is surfaced BEFORE the
    customer writes anything, so this must be able to load with the page: it reads two indexed tables
    and makes no network call.

    ⭐ The same read backs the AI assistant's refusal panel and the MCP server, so all three surfaces
    answer from one implementation rather than three that drift.

    ⛔ Relevance is a real test. A maintenance window is returned only while it is OPEN and only when it
    touches a region this organisation actually has a site in. Telling a customer a known outage
    explains them when it does not is worse than saying nothing.

    ⛔ The organisation comes from the caller's own scope; there is no `org_id` parameter. An attacker-
    chosen one would be a cross-tenant read of another tenant's placement footprint.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListAffectingStatusIncidentsResponse200
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ListAffectingStatusIncidentsResponse200]:
    """Open status incidents that affect the caller's own services.

     ⚖️ Owner, 2026-08-24: *"when the ai things check sites and people submit tickets and things, does it
    count for outages and like tell them this is caused by x outage and we are working on it already no
    need to submit a ticket type of thing and link them to status to follow for updates when it's
    resolved."*

    ⭐ Deliberately CHEAP and separate from `POST /v1/tickets/deflect`, which runs live DNS-backed probes
    and is therefore behind a button. The requirement is that an open incident is surfaced BEFORE the
    customer writes anything, so this must be able to load with the page: it reads two indexed tables
    and makes no network call.

    ⭐ The same read backs the AI assistant's refusal panel and the MCP server, so all three surfaces
    answer from one implementation rather than three that drift.

    ⛔ Relevance is a real test. A maintenance window is returned only while it is OPEN and only when it
    touches a region this organisation actually has a site in. Telling a customer a known outage
    explains them when it does not is worse than saying nothing.

    ⛔ The organisation comes from the caller's own scope; there is no `org_id` parameter. An attacker-
    chosen one would be a cross-tenant read of another tenant's placement footprint.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListAffectingStatusIncidentsResponse200]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | ListAffectingStatusIncidentsResponse200 | None:
    """Open status incidents that affect the caller's own services.

     ⚖️ Owner, 2026-08-24: *"when the ai things check sites and people submit tickets and things, does it
    count for outages and like tell them this is caused by x outage and we are working on it already no
    need to submit a ticket type of thing and link them to status to follow for updates when it's
    resolved."*

    ⭐ Deliberately CHEAP and separate from `POST /v1/tickets/deflect`, which runs live DNS-backed probes
    and is therefore behind a button. The requirement is that an open incident is surfaced BEFORE the
    customer writes anything, so this must be able to load with the page: it reads two indexed tables
    and makes no network call.

    ⭐ The same read backs the AI assistant's refusal panel and the MCP server, so all three surfaces
    answer from one implementation rather than three that drift.

    ⛔ Relevance is a real test. A maintenance window is returned only while it is OPEN and only when it
    touches a region this organisation actually has a site in. Telling a customer a known outage
    explains them when it does not is worse than saying nothing.

    ⛔ The organisation comes from the caller's own scope; there is no `org_id` parameter. An attacker-
    chosen one would be a cross-tenant read of another tenant's placement footprint.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListAffectingStatusIncidentsResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
