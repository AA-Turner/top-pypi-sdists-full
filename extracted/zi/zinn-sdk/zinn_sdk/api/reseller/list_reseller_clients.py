from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_reseller_clients_status import ListResellerClientsStatus
from ...models.reseller_client_page import ResellerClientPage
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    org_id: UUID | Unset = UNSET,
    status: ListResellerClientsStatus | Unset = ListResellerClientsStatus.OPEN,
    q: str | Unset = UNSET,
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

    params["q"] = q

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/reseller/clients",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ResellerClientPage | None:
    if response.status_code == 200:
        response_200 = ResellerClientPage.from_dict(response.json())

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
) -> Response[Error | ResellerClientPage]:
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
    status: ListResellerClientsStatus | Unset = ListResellerClientsStatus.OPEN,
    q: str | Unset = UNSET,
) -> Response[Error | ResellerClientPage]:
    """Your client accounts, searchable, with their sites, plan and what they owe.

     One row per client organization directly beneath yours. Closed clients are hidden unless you ask for
    them (`status=closed` or `status=all`). Each row carries how many live sites the client has, its
    current plan (`plan_code` and `plan_name` are null for a client with no package yet: it can do
    nothing until you give it one) and the unpaid total of its due and overdue invoices, per currency.
    `counts` gives the number of clients in each status for the whole list, not just this page. Cursor-
    paginated. Requires `reseller.view`.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        status (ListResellerClientsStatus | Unset):  Default: ListResellerClientsStatus.OPEN.
        q (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ResellerClientPage]
    """

    kwargs = _get_kwargs(
        cursor=cursor,
        limit=limit,
        org_id=org_id,
        status=status,
        q=q,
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
    status: ListResellerClientsStatus | Unset = ListResellerClientsStatus.OPEN,
    q: str | Unset = UNSET,
) -> Error | ResellerClientPage | None:
    """Your client accounts, searchable, with their sites, plan and what they owe.

     One row per client organization directly beneath yours. Closed clients are hidden unless you ask for
    them (`status=closed` or `status=all`). Each row carries how many live sites the client has, its
    current plan (`plan_code` and `plan_name` are null for a client with no package yet: it can do
    nothing until you give it one) and the unpaid total of its due and overdue invoices, per currency.
    `counts` gives the number of clients in each status for the whole list, not just this page. Cursor-
    paginated. Requires `reseller.view`.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        status (ListResellerClientsStatus | Unset):  Default: ListResellerClientsStatus.OPEN.
        q (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ResellerClientPage
    """

    return sync_detailed(
        client=client,
        cursor=cursor,
        limit=limit,
        org_id=org_id,
        status=status,
        q=q,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    org_id: UUID | Unset = UNSET,
    status: ListResellerClientsStatus | Unset = ListResellerClientsStatus.OPEN,
    q: str | Unset = UNSET,
) -> Response[Error | ResellerClientPage]:
    """Your client accounts, searchable, with their sites, plan and what they owe.

     One row per client organization directly beneath yours. Closed clients are hidden unless you ask for
    them (`status=closed` or `status=all`). Each row carries how many live sites the client has, its
    current plan (`plan_code` and `plan_name` are null for a client with no package yet: it can do
    nothing until you give it one) and the unpaid total of its due and overdue invoices, per currency.
    `counts` gives the number of clients in each status for the whole list, not just this page. Cursor-
    paginated. Requires `reseller.view`.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        status (ListResellerClientsStatus | Unset):  Default: ListResellerClientsStatus.OPEN.
        q (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ResellerClientPage]
    """

    kwargs = _get_kwargs(
        cursor=cursor,
        limit=limit,
        org_id=org_id,
        status=status,
        q=q,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    org_id: UUID | Unset = UNSET,
    status: ListResellerClientsStatus | Unset = ListResellerClientsStatus.OPEN,
    q: str | Unset = UNSET,
) -> Error | ResellerClientPage | None:
    """Your client accounts, searchable, with their sites, plan and what they owe.

     One row per client organization directly beneath yours. Closed clients are hidden unless you ask for
    them (`status=closed` or `status=all`). Each row carries how many live sites the client has, its
    current plan (`plan_code` and `plan_name` are null for a client with no package yet: it can do
    nothing until you give it one) and the unpaid total of its due and overdue invoices, per currency.
    `counts` gives the number of clients in each status for the whole list, not just this page. Cursor-
    paginated. Requires `reseller.view`.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        status (ListResellerClientsStatus | Unset):  Default: ListResellerClientsStatus.OPEN.
        q (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ResellerClientPage
    """

    return (
        await asyncio_detailed(
            client=client,
            cursor=cursor,
            limit=limit,
            org_id=org_id,
            status=status,
            q=q,
        )
    ).parsed
