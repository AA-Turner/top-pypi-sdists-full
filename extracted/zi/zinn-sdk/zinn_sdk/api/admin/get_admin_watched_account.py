from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_watched_account_envelope import AdminWatchedAccountEnvelope
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    org_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/watched-accounts/{org_id}".format(
            org_id=quote(str(org_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminWatchedAccountEnvelope | Error | None:
    if response.status_code == 200:
        response_200 = AdminWatchedAccountEnvelope.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AdminWatchedAccountEnvelope | Error]:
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
) -> Response[AdminWatchedAccountEnvelope | Error]:
    """The active watch on one account, for the staff warning (staff).

     docs/1174 §3.7. `data` is the account's ACTIVE watch — the banned account it is possibly linked to,
    the ban reason and date, and the evidence — or `null` when it is not watched. Backs the warning on
    the admin customer, site and ticket screens, so any of `abuse.view`, `customer.view`, `tickets.view`
    or `sites.view` may read it. Never shown to a customer.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminWatchedAccountEnvelope | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> AdminWatchedAccountEnvelope | Error | None:
    """The active watch on one account, for the staff warning (staff).

     docs/1174 §3.7. `data` is the account's ACTIVE watch — the banned account it is possibly linked to,
    the ban reason and date, and the evidence — or `null` when it is not watched. Backs the warning on
    the admin customer, site and ticket screens, so any of `abuse.view`, `customer.view`, `tickets.view`
    or `sites.view` may read it. Never shown to a customer.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminWatchedAccountEnvelope | Error
    """

    return sync_detailed(
        org_id=org_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdminWatchedAccountEnvelope | Error]:
    """The active watch on one account, for the staff warning (staff).

     docs/1174 §3.7. `data` is the account's ACTIVE watch — the banned account it is possibly linked to,
    the ban reason and date, and the evidence — or `null` when it is not watched. Backs the warning on
    the admin customer, site and ticket screens, so any of `abuse.view`, `customer.view`, `tickets.view`
    or `sites.view` may read it. Never shown to a customer.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminWatchedAccountEnvelope | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> AdminWatchedAccountEnvelope | Error | None:
    """The active watch on one account, for the staff warning (staff).

     docs/1174 §3.7. `data` is the account's ACTIVE watch — the banned account it is possibly linked to,
    the ban reason and date, and the evidence — or `null` when it is not watched. Backs the warning on
    the admin customer, site and ticket screens, so any of `abuse.view`, `customer.view`, `tickets.view`
    or `sites.view` may read it. Never shown to a customer.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminWatchedAccountEnvelope | Error
    """

    return (
        await asyncio_detailed(
            org_id=org_id,
            client=client,
        )
    ).parsed
