from http import HTTPStatus
from typing import Any, cast
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_board_page import AdminBoardPage
from ...models.error import Error
from ...models.list_admin_agency_boards_archived import ListAdminAgencyBoardsArchived
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
    q: str | Unset = UNSET,
    archived: ListAdminAgencyBoardsArchived | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params["q"] = q

    json_archived: str | Unset = UNSET
    if not isinstance(archived, Unset):
        json_archived = archived.value

    params["archived"] = json_archived

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/boards",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminBoardPage | Any | Error | None:
    if response.status_code == 200:
        response_200 = AdminBoardPage.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = cast(Any, None)
        return response_400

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
) -> Response[AdminBoardPage | Any | Error]:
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
    q: str | Unset = UNSET,
    archived: ListAdminAgencyBoardsArchived | Unset = UNSET,
) -> Response[AdminBoardPage | Any | Error]:
    """List every project board across every organization.

     The staff view of every agency project board on the platform. It reads on the privileged connection
    because staff reads legitimately cross tenants: the customer endpoint scopes on the caller's org
    subtree, and a customer's agency org is never inside the staff org's subtree, so asking it as staff
    returns `200` with an empty list rather than a refusal.

    The response always carries `boards_total` — the unfiltered platform population, counted before any
    filter — so an empty `items` can be told apart from a read that could see nothing.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        q (str | Unset):
        archived (ListAdminAgencyBoardsArchived | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminBoardPage | Any | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        q=q,
        archived=archived,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    q: str | Unset = UNSET,
    archived: ListAdminAgencyBoardsArchived | Unset = UNSET,
) -> AdminBoardPage | Any | Error | None:
    """List every project board across every organization.

     The staff view of every agency project board on the platform. It reads on the privileged connection
    because staff reads legitimately cross tenants: the customer endpoint scopes on the caller's org
    subtree, and a customer's agency org is never inside the staff org's subtree, so asking it as staff
    returns `200` with an empty list rather than a refusal.

    The response always carries `boards_total` — the unfiltered platform population, counted before any
    filter — so an empty `items` can be told apart from a read that could see nothing.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        q (str | Unset):
        archived (ListAdminAgencyBoardsArchived | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminBoardPage | Any | Error
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
        q=q,
        archived=archived,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    q: str | Unset = UNSET,
    archived: ListAdminAgencyBoardsArchived | Unset = UNSET,
) -> Response[AdminBoardPage | Any | Error]:
    """List every project board across every organization.

     The staff view of every agency project board on the platform. It reads on the privileged connection
    because staff reads legitimately cross tenants: the customer endpoint scopes on the caller's org
    subtree, and a customer's agency org is never inside the staff org's subtree, so asking it as staff
    returns `200` with an empty list rather than a refusal.

    The response always carries `boards_total` — the unfiltered platform population, counted before any
    filter — so an empty `items` can be told apart from a read that could see nothing.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        q (str | Unset):
        archived (ListAdminAgencyBoardsArchived | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminBoardPage | Any | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        q=q,
        archived=archived,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    q: str | Unset = UNSET,
    archived: ListAdminAgencyBoardsArchived | Unset = UNSET,
) -> AdminBoardPage | Any | Error | None:
    """List every project board across every organization.

     The staff view of every agency project board on the platform. It reads on the privileged connection
    because staff reads legitimately cross tenants: the customer endpoint scopes on the caller's org
    subtree, and a customer's agency org is never inside the staff org's subtree, so asking it as staff
    returns `200` with an empty list rather than a refusal.

    The response always carries `boards_total` — the unfiltered platform population, counted before any
    filter — so an empty `items` can be told apart from a read that could see nothing.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        q (str | Unset):
        archived (ListAdminAgencyBoardsArchived | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminBoardPage | Any | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
            q=q,
            archived=archived,
        )
    ).parsed
