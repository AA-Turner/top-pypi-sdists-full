from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.ticket_kind_value import TicketKindValue
from ...models.ticket_page import TicketPage
from ...models.ticket_status import TicketStatus
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    status: TicketStatus | Unset = UNSET,
    site_id: UUID | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
    kind: TicketKindValue | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["cursor"] = cursor

    params["limit"] = limit

    json_status: str | Unset = UNSET
    if not isinstance(status, Unset):
        json_status = status.value

    params["status"] = json_status

    json_site_id: str | Unset = UNSET
    if not isinstance(site_id, Unset):
        json_site_id = str(site_id)
    params["site_id"] = json_site_id

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    json_kind: str | Unset = UNSET
    if not isinstance(kind, Unset):
        json_kind = kind.value

    params["kind"] = json_kind

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/tickets",
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | TicketPage | None:
    if response.status_code == 200:
        response_200 = TicketPage.from_dict(response.json())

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | TicketPage]:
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
    status: TicketStatus | Unset = UNSET,
    site_id: UUID | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
    kind: TicketKindValue | Unset = UNSET,
) -> Response[Error | TicketPage]:
    """List the organization's support tickets.

     The org's support tickets in creation order (the cursor keysets over the time-ordered id). Cursor-
    paginated and RLS-scoped to the caller's org subtree; requires `tickets.view`.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        status (TicketStatus | Unset): Where a ticket sits in its lifecycle. `open` = waiting on
            us; `pending` = waiting on the customer; `solved` = we believe it is resolved and a
            customer reply reopens it; `closed` = terminal until staff reopen it.
        site_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        kind (TicketKindValue | Unset): Whether the customer is reporting a problem or suggesting
            an improvement (docs/41, docs/1006). Every ticket that predates the field is a `problem`.
            `feature_request` (the dashboard's "Request a feature": an integration, a feature, an add-
            on or a bigger size of something we sell) and `bug_report` (the dashboard's "Report a
            bug") go to the team with no AI attempt and reach staff as a labelled notice (FEATREQ,
            owner 2026-11-29).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TicketPage]
    """

    kwargs = _get_kwargs(
        cursor=cursor,
        limit=limit,
        status=status,
        site_id=site_id,
        org_id=org_id,
        kind=kind,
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
    status: TicketStatus | Unset = UNSET,
    site_id: UUID | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
    kind: TicketKindValue | Unset = UNSET,
) -> Error | TicketPage | None:
    """List the organization's support tickets.

     The org's support tickets in creation order (the cursor keysets over the time-ordered id). Cursor-
    paginated and RLS-scoped to the caller's org subtree; requires `tickets.view`.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        status (TicketStatus | Unset): Where a ticket sits in its lifecycle. `open` = waiting on
            us; `pending` = waiting on the customer; `solved` = we believe it is resolved and a
            customer reply reopens it; `closed` = terminal until staff reopen it.
        site_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        kind (TicketKindValue | Unset): Whether the customer is reporting a problem or suggesting
            an improvement (docs/41, docs/1006). Every ticket that predates the field is a `problem`.
            `feature_request` (the dashboard's "Request a feature": an integration, a feature, an add-
            on or a bigger size of something we sell) and `bug_report` (the dashboard's "Report a
            bug") go to the team with no AI attempt and reach staff as a labelled notice (FEATREQ,
            owner 2026-11-29).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TicketPage
    """

    return sync_detailed(
        client=client,
        cursor=cursor,
        limit=limit,
        status=status,
        site_id=site_id,
        org_id=org_id,
        kind=kind,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    status: TicketStatus | Unset = UNSET,
    site_id: UUID | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
    kind: TicketKindValue | Unset = UNSET,
) -> Response[Error | TicketPage]:
    """List the organization's support tickets.

     The org's support tickets in creation order (the cursor keysets over the time-ordered id). Cursor-
    paginated and RLS-scoped to the caller's org subtree; requires `tickets.view`.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        status (TicketStatus | Unset): Where a ticket sits in its lifecycle. `open` = waiting on
            us; `pending` = waiting on the customer; `solved` = we believe it is resolved and a
            customer reply reopens it; `closed` = terminal until staff reopen it.
        site_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        kind (TicketKindValue | Unset): Whether the customer is reporting a problem or suggesting
            an improvement (docs/41, docs/1006). Every ticket that predates the field is a `problem`.
            `feature_request` (the dashboard's "Request a feature": an integration, a feature, an add-
            on or a bigger size of something we sell) and `bug_report` (the dashboard's "Report a
            bug") go to the team with no AI attempt and reach staff as a labelled notice (FEATREQ,
            owner 2026-11-29).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TicketPage]
    """

    kwargs = _get_kwargs(
        cursor=cursor,
        limit=limit,
        status=status,
        site_id=site_id,
        org_id=org_id,
        kind=kind,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    status: TicketStatus | Unset = UNSET,
    site_id: UUID | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
    kind: TicketKindValue | Unset = UNSET,
) -> Error | TicketPage | None:
    """List the organization's support tickets.

     The org's support tickets in creation order (the cursor keysets over the time-ordered id). Cursor-
    paginated and RLS-scoped to the caller's org subtree; requires `tickets.view`.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        status (TicketStatus | Unset): Where a ticket sits in its lifecycle. `open` = waiting on
            us; `pending` = waiting on the customer; `solved` = we believe it is resolved and a
            customer reply reopens it; `closed` = terminal until staff reopen it.
        site_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        kind (TicketKindValue | Unset): Whether the customer is reporting a problem or suggesting
            an improvement (docs/41, docs/1006). Every ticket that predates the field is a `problem`.
            `feature_request` (the dashboard's "Request a feature": an integration, a feature, an add-
            on or a bigger size of something we sell) and `bug_report` (the dashboard's "Report a
            bug") go to the team with no AI attempt and reach staff as a labelled notice (FEATREQ,
            owner 2026-11-29).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TicketPage
    """

    return (
        await asyncio_detailed(
            client=client,
            cursor=cursor,
            limit=limit,
            status=status,
            site_id=site_id,
            org_id=org_id,
            kind=kind,
        )
    ).parsed
