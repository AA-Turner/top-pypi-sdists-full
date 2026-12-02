from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.created_id import CreatedId
from ...models.error import Error
from ...models.support_restriction_create import SupportRestrictionCreate
from ...types import Response


def _get_kwargs(
    org_id: UUID,
    *,
    body: SupportRestrictionCreate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/orgs/{org_id}/support-restrictions".format(
            org_id=quote(str(org_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> CreatedId | Error | None:
    if response.status_code == 201:
        response_201 = CreatedId.from_dict(response.json())

        return response_201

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[CreatedId | Error]:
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
    body: SupportRestrictionCreate,
) -> Response[CreatedId | Error]:
    """Restrict an organization from submitting to support.

     Stops an organization opening new tickets (`new_tickets`) or opening tickets and replying (`all`),
    for a fixed period or permanently.

    ⛔ `reason` is mandatory and is shown to the customer. A restriction nobody can explain is one nobody
    can lift with confidence, and the agent who has to justify it is never the one who applied it.
    Audit-logged with the acting staff user.

    ⛔ `duration_hours: null` means **permanent**. Requires staff `tickets.manage`.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SupportRestrictionCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CreatedId | Error]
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
    body: SupportRestrictionCreate,
) -> CreatedId | Error | None:
    """Restrict an organization from submitting to support.

     Stops an organization opening new tickets (`new_tickets`) or opening tickets and replying (`all`),
    for a fixed period or permanently.

    ⛔ `reason` is mandatory and is shown to the customer. A restriction nobody can explain is one nobody
    can lift with confidence, and the agent who has to justify it is never the one who applied it.
    Audit-logged with the acting staff user.

    ⛔ `duration_hours: null` means **permanent**. Requires staff `tickets.manage`.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SupportRestrictionCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CreatedId | Error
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
    body: SupportRestrictionCreate,
) -> Response[CreatedId | Error]:
    """Restrict an organization from submitting to support.

     Stops an organization opening new tickets (`new_tickets`) or opening tickets and replying (`all`),
    for a fixed period or permanently.

    ⛔ `reason` is mandatory and is shown to the customer. A restriction nobody can explain is one nobody
    can lift with confidence, and the agent who has to justify it is never the one who applied it.
    Audit-logged with the acting staff user.

    ⛔ `duration_hours: null` means **permanent**. Requires staff `tickets.manage`.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SupportRestrictionCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CreatedId | Error]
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
    body: SupportRestrictionCreate,
) -> CreatedId | Error | None:
    """Restrict an organization from submitting to support.

     Stops an organization opening new tickets (`new_tickets`) or opening tickets and replying (`all`),
    for a fixed period or permanently.

    ⛔ `reason` is mandatory and is shown to the customer. A restriction nobody can explain is one nobody
    can lift with confidence, and the agent who has to justify it is never the one who applied it.
    Audit-logged with the acting staff user.

    ⛔ `duration_hours: null` means **permanent**. Requires staff `tickets.manage`.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SupportRestrictionCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CreatedId | Error
    """

    return (
        await asyncio_detailed(
            org_id=org_id,
            client=client,
            body=body,
        )
    ).parsed
