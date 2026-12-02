from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.staff_customer_agent_answer import StaffCustomerAgentAnswer
from ...models.staff_customer_agent_ask import StaffCustomerAgentAsk
from ...types import Response


def _get_kwargs(
    org_id: UUID,
    *,
    body: StaffCustomerAgentAsk,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/ai/agent/customers/{org_id}/ask".format(
            org_id=quote(str(org_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | StaffCustomerAgentAnswer | None:
    if response.status_code == 200:
        response_200 = StaffCustomerAgentAnswer.from_dict(response.json())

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
) -> Response[Error | StaffCustomerAgentAnswer]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: StaffCustomerAgentAsk,
) -> Response[Error | StaffCustomerAgentAnswer]:
    """Ask the staff AI agent about a whole customer, or have it draft a ticket reply.

     The agent reads the customer's record — account, sites, tickets, billing and audit trail — and
    answers, summarises their history, and may raise proposals against any of THIS customer's sites
    (never another's). With `ticket_id` it also reads that ticket's thread and drafts a reply, which is
    returned as text and **never sent**.

    ⛔ **Each part of the record is included only if the calling operator holds the permission its own
    screen needs** (`sites.view`, `tickets.view`, `billing.view`, `audit.read`); `sections` says which
    parts the agent could read. Drafting needs `tickets.view` and `tickets.reply`. Metered on the
    platform's own AI budget and audit-logged as `agent.staff.customer_answered`. A failed vendor call
    carries the classified `error.failure` (`VendorFailure`). Requires `customer.view`.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (StaffCustomerAgentAsk):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StaffCustomerAgentAnswer]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: StaffCustomerAgentAsk,
) -> Error | StaffCustomerAgentAnswer | None:
    """Ask the staff AI agent about a whole customer, or have it draft a ticket reply.

     The agent reads the customer's record — account, sites, tickets, billing and audit trail — and
    answers, summarises their history, and may raise proposals against any of THIS customer's sites
    (never another's). With `ticket_id` it also reads that ticket's thread and drafts a reply, which is
    returned as text and **never sent**.

    ⛔ **Each part of the record is included only if the calling operator holds the permission its own
    screen needs** (`sites.view`, `tickets.view`, `billing.view`, `audit.read`); `sections` says which
    parts the agent could read. Drafting needs `tickets.view` and `tickets.reply`. Metered on the
    platform's own AI budget and audit-logged as `agent.staff.customer_answered`. A failed vendor call
    carries the classified `error.failure` (`VendorFailure`). Requires `customer.view`.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (StaffCustomerAgentAsk):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StaffCustomerAgentAnswer
    """

    return sync_detailed(
        org_id=org_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: StaffCustomerAgentAsk,
) -> Response[Error | StaffCustomerAgentAnswer]:
    """Ask the staff AI agent about a whole customer, or have it draft a ticket reply.

     The agent reads the customer's record — account, sites, tickets, billing and audit trail — and
    answers, summarises their history, and may raise proposals against any of THIS customer's sites
    (never another's). With `ticket_id` it also reads that ticket's thread and drafts a reply, which is
    returned as text and **never sent**.

    ⛔ **Each part of the record is included only if the calling operator holds the permission its own
    screen needs** (`sites.view`, `tickets.view`, `billing.view`, `audit.read`); `sections` says which
    parts the agent could read. Drafting needs `tickets.view` and `tickets.reply`. Metered on the
    platform's own AI budget and audit-logged as `agent.staff.customer_answered`. A failed vendor call
    carries the classified `error.failure` (`VendorFailure`). Requires `customer.view`.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (StaffCustomerAgentAsk):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StaffCustomerAgentAnswer]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: StaffCustomerAgentAsk,
) -> Error | StaffCustomerAgentAnswer | None:
    """Ask the staff AI agent about a whole customer, or have it draft a ticket reply.

     The agent reads the customer's record — account, sites, tickets, billing and audit trail — and
    answers, summarises their history, and may raise proposals against any of THIS customer's sites
    (never another's). With `ticket_id` it also reads that ticket's thread and drafts a reply, which is
    returned as text and **never sent**.

    ⛔ **Each part of the record is included only if the calling operator holds the permission its own
    screen needs** (`sites.view`, `tickets.view`, `billing.view`, `audit.read`); `sections` says which
    parts the agent could read. Drafting needs `tickets.view` and `tickets.reply`. Metered on the
    platform's own AI budget and audit-logged as `agent.staff.customer_answered`. A failed vendor call
    carries the classified `error.failure` (`VendorFailure`). Requires `customer.view`.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (StaffCustomerAgentAsk):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StaffCustomerAgentAnswer
    """

    return (
        await asyncio_detailed(
            org_id=org_id,
            client=client,
            body=body,
        )
    ).parsed
