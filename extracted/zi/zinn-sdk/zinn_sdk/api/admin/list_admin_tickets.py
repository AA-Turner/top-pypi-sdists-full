from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_ticket_page import AdminTicketPage
from ...models.error import Error
from ...models.list_admin_tickets_category import ListAdminTicketsCategory
from ...models.list_admin_tickets_status import ListAdminTicketsStatus
from ...models.list_admin_tickets_team_queue import ListAdminTicketsTeamQueue
from ...models.plugin_support_product import PluginSupportProduct
from ...models.ticket_kind_value import TicketKindValue
from ...models.ticket_priority import TicketPriority
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    status: ListAdminTicketsStatus | Unset = UNSET,
    priority: TicketPriority | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
    assignee: str | Unset = UNSET,
    q: str | Unset = UNSET,
    product: PluginSupportProduct | Unset = UNSET,
    team_queue: ListAdminTicketsTeamQueue | Unset = UNSET,
    kind: TicketKindValue | Unset = UNSET,
    category: ListAdminTicketsCategory | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["cursor"] = cursor

    params["limit"] = limit

    json_status: str | Unset = UNSET
    if not isinstance(status, Unset):
        json_status = status.value

    params["status"] = json_status

    json_priority: str | Unset = UNSET
    if not isinstance(priority, Unset):
        json_priority = priority.value

    params["priority"] = json_priority

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params["assignee"] = assignee

    params["q"] = q

    json_product: str | Unset = UNSET
    if not isinstance(product, Unset):
        json_product = product.value

    params["product"] = json_product

    json_team_queue: str | Unset = UNSET
    if not isinstance(team_queue, Unset):
        json_team_queue = team_queue.value

    params["team_queue"] = json_team_queue

    json_kind: str | Unset = UNSET
    if not isinstance(kind, Unset):
        json_kind = kind.value

    params["kind"] = json_kind

    json_category: str | Unset = UNSET
    if not isinstance(category, Unset):
        json_category = category.value

    params["category"] = json_category

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/tickets",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminTicketPage | Error | None:
    if response.status_code == 200:
        response_200 = AdminTicketPage.from_dict(response.json())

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
) -> Response[AdminTicketPage | Error]:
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
    status: ListAdminTicketsStatus | Unset = UNSET,
    priority: TicketPriority | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
    assignee: str | Unset = UNSET,
    q: str | Unset = UNSET,
    product: PluginSupportProduct | Unset = UNSET,
    team_queue: ListAdminTicketsTeamQueue | Unset = UNSET,
    kind: TicketKindValue | Unset = UNSET,
    category: ListAdminTicketsCategory | Unset = UNSET,
) -> Response[AdminTicketPage | Error]:
    """List support tickets across all customers.

     The staff ticket queue — every tenant's tickets in creation order (the cursor keysets over the time-
    ordered id). Staff only (a member of the platform staff org) plus `tickets.view`; a customer holding
    `tickets.view` is rejected because this read crosses tenants. Cursor-paginated.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        status (ListAdminTicketsStatus | Unset):
        priority (TicketPriority | Unset): How urgent the ticket is. The customer may propose one;
            staff decide.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        assignee (str | Unset):
        q (str | Unset):
        product (PluginSupportProduct | Unset): A product plugin support is offered for. Adding
            one is a registry entry in `engine/pluginsupport/products.py`, not a new endpoint.
        team_queue (ListAdminTicketsTeamQueue | Unset):
        kind (TicketKindValue | Unset): Whether the customer is reporting a problem or suggesting
            an improvement (docs/41, docs/1006). Every ticket that predates the field is a `problem`.
            `feature_request` (the dashboard's "Request a feature": an integration, a feature, an add-
            on or a bigger size of something we sell) and `bug_report` (the dashboard's "Report a
            bug") go to the team with no AI attempt and reach staff as a labelled notice (FEATREQ,
            owner 2026-11-29).
        category (ListAdminTicketsCategory | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminTicketPage | Error]
    """

    kwargs = _get_kwargs(
        cursor=cursor,
        limit=limit,
        status=status,
        priority=priority,
        org_id=org_id,
        assignee=assignee,
        q=q,
        product=product,
        team_queue=team_queue,
        kind=kind,
        category=category,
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
    status: ListAdminTicketsStatus | Unset = UNSET,
    priority: TicketPriority | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
    assignee: str | Unset = UNSET,
    q: str | Unset = UNSET,
    product: PluginSupportProduct | Unset = UNSET,
    team_queue: ListAdminTicketsTeamQueue | Unset = UNSET,
    kind: TicketKindValue | Unset = UNSET,
    category: ListAdminTicketsCategory | Unset = UNSET,
) -> AdminTicketPage | Error | None:
    """List support tickets across all customers.

     The staff ticket queue — every tenant's tickets in creation order (the cursor keysets over the time-
    ordered id). Staff only (a member of the platform staff org) plus `tickets.view`; a customer holding
    `tickets.view` is rejected because this read crosses tenants. Cursor-paginated.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        status (ListAdminTicketsStatus | Unset):
        priority (TicketPriority | Unset): How urgent the ticket is. The customer may propose one;
            staff decide.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        assignee (str | Unset):
        q (str | Unset):
        product (PluginSupportProduct | Unset): A product plugin support is offered for. Adding
            one is a registry entry in `engine/pluginsupport/products.py`, not a new endpoint.
        team_queue (ListAdminTicketsTeamQueue | Unset):
        kind (TicketKindValue | Unset): Whether the customer is reporting a problem or suggesting
            an improvement (docs/41, docs/1006). Every ticket that predates the field is a `problem`.
            `feature_request` (the dashboard's "Request a feature": an integration, a feature, an add-
            on or a bigger size of something we sell) and `bug_report` (the dashboard's "Report a
            bug") go to the team with no AI attempt and reach staff as a labelled notice (FEATREQ,
            owner 2026-11-29).
        category (ListAdminTicketsCategory | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminTicketPage | Error
    """

    return sync_detailed(
        client=client,
        cursor=cursor,
        limit=limit,
        status=status,
        priority=priority,
        org_id=org_id,
        assignee=assignee,
        q=q,
        product=product,
        team_queue=team_queue,
        kind=kind,
        category=category,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    status: ListAdminTicketsStatus | Unset = UNSET,
    priority: TicketPriority | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
    assignee: str | Unset = UNSET,
    q: str | Unset = UNSET,
    product: PluginSupportProduct | Unset = UNSET,
    team_queue: ListAdminTicketsTeamQueue | Unset = UNSET,
    kind: TicketKindValue | Unset = UNSET,
    category: ListAdminTicketsCategory | Unset = UNSET,
) -> Response[AdminTicketPage | Error]:
    """List support tickets across all customers.

     The staff ticket queue — every tenant's tickets in creation order (the cursor keysets over the time-
    ordered id). Staff only (a member of the platform staff org) plus `tickets.view`; a customer holding
    `tickets.view` is rejected because this read crosses tenants. Cursor-paginated.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        status (ListAdminTicketsStatus | Unset):
        priority (TicketPriority | Unset): How urgent the ticket is. The customer may propose one;
            staff decide.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        assignee (str | Unset):
        q (str | Unset):
        product (PluginSupportProduct | Unset): A product plugin support is offered for. Adding
            one is a registry entry in `engine/pluginsupport/products.py`, not a new endpoint.
        team_queue (ListAdminTicketsTeamQueue | Unset):
        kind (TicketKindValue | Unset): Whether the customer is reporting a problem or suggesting
            an improvement (docs/41, docs/1006). Every ticket that predates the field is a `problem`.
            `feature_request` (the dashboard's "Request a feature": an integration, a feature, an add-
            on or a bigger size of something we sell) and `bug_report` (the dashboard's "Report a
            bug") go to the team with no AI attempt and reach staff as a labelled notice (FEATREQ,
            owner 2026-11-29).
        category (ListAdminTicketsCategory | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminTicketPage | Error]
    """

    kwargs = _get_kwargs(
        cursor=cursor,
        limit=limit,
        status=status,
        priority=priority,
        org_id=org_id,
        assignee=assignee,
        q=q,
        product=product,
        team_queue=team_queue,
        kind=kind,
        category=category,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    status: ListAdminTicketsStatus | Unset = UNSET,
    priority: TicketPriority | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
    assignee: str | Unset = UNSET,
    q: str | Unset = UNSET,
    product: PluginSupportProduct | Unset = UNSET,
    team_queue: ListAdminTicketsTeamQueue | Unset = UNSET,
    kind: TicketKindValue | Unset = UNSET,
    category: ListAdminTicketsCategory | Unset = UNSET,
) -> AdminTicketPage | Error | None:
    """List support tickets across all customers.

     The staff ticket queue — every tenant's tickets in creation order (the cursor keysets over the time-
    ordered id). Staff only (a member of the platform staff org) plus `tickets.view`; a customer holding
    `tickets.view` is rejected because this read crosses tenants. Cursor-paginated.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        status (ListAdminTicketsStatus | Unset):
        priority (TicketPriority | Unset): How urgent the ticket is. The customer may propose one;
            staff decide.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        assignee (str | Unset):
        q (str | Unset):
        product (PluginSupportProduct | Unset): A product plugin support is offered for. Adding
            one is a registry entry in `engine/pluginsupport/products.py`, not a new endpoint.
        team_queue (ListAdminTicketsTeamQueue | Unset):
        kind (TicketKindValue | Unset): Whether the customer is reporting a problem or suggesting
            an improvement (docs/41, docs/1006). Every ticket that predates the field is a `problem`.
            `feature_request` (the dashboard's "Request a feature": an integration, a feature, an add-
            on or a bigger size of something we sell) and `bug_report` (the dashboard's "Report a
            bug") go to the team with no AI attempt and reach staff as a labelled notice (FEATREQ,
            owner 2026-11-29).
        category (ListAdminTicketsCategory | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminTicketPage | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            cursor=cursor,
            limit=limit,
            status=status,
            priority=priority,
            org_id=org_id,
            assignee=assignee,
            q=q,
            product=product,
            team_queue=team_queue,
            kind=kind,
            category=category,
        )
    ).parsed
