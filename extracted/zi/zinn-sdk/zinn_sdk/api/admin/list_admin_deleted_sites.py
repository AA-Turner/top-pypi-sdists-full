from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.deleted_site_page import DeletedSitePage
from ...models.error import Error
from ...models.list_admin_deleted_sites_owner import ListAdminDeletedSitesOwner
from ...models.list_admin_deleted_sites_reason import ListAdminDeletedSitesReason
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    org_id: UUID | Unset = UNSET,
    reason: ListAdminDeletedSitesReason | Unset = UNSET,
    within_days: int | Unset = UNSET,
    owner: ListAdminDeletedSitesOwner | Unset = ListAdminDeletedSitesOwner.ALL,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["cursor"] = cursor

    params["limit"] = limit

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    json_reason: str | Unset = UNSET
    if not isinstance(reason, Unset):
        json_reason = reason.value

    params["reason"] = json_reason

    params["within_days"] = within_days

    json_owner: str | Unset = UNSET
    if not isinstance(owner, Unset):
        json_owner = owner.value

    params["owner"] = json_owner

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/deleted-sites",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> DeletedSitePage | Error | None:
    if response.status_code == 200:
        response_200 = DeletedSitePage.from_dict(response.json())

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
) -> Response[DeletedSitePage | Error]:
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
    reason: ListAdminDeletedSitesReason | Unset = UNSET,
    within_days: int | Unset = UNSET,
    owner: ListAdminDeletedSitesOwner | Unset = ListAdminDeletedSitesOwner.ALL,
) -> Response[DeletedSitePage | Error]:
    """List deleted sites across every organization.

     The staff view of everything that has been deleted, newest first, optionally filtered to one org or
    one reason. Staff see `abuse` removals as restorable; a customer does not.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        reason (ListAdminDeletedSitesReason | Unset):
        within_days (int | Unset):
        owner (ListAdminDeletedSitesOwner | Unset):  Default: ListAdminDeletedSitesOwner.ALL.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DeletedSitePage | Error]
    """

    kwargs = _get_kwargs(
        cursor=cursor,
        limit=limit,
        org_id=org_id,
        reason=reason,
        within_days=within_days,
        owner=owner,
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
    reason: ListAdminDeletedSitesReason | Unset = UNSET,
    within_days: int | Unset = UNSET,
    owner: ListAdminDeletedSitesOwner | Unset = ListAdminDeletedSitesOwner.ALL,
) -> DeletedSitePage | Error | None:
    """List deleted sites across every organization.

     The staff view of everything that has been deleted, newest first, optionally filtered to one org or
    one reason. Staff see `abuse` removals as restorable; a customer does not.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        reason (ListAdminDeletedSitesReason | Unset):
        within_days (int | Unset):
        owner (ListAdminDeletedSitesOwner | Unset):  Default: ListAdminDeletedSitesOwner.ALL.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DeletedSitePage | Error
    """

    return sync_detailed(
        client=client,
        cursor=cursor,
        limit=limit,
        org_id=org_id,
        reason=reason,
        within_days=within_days,
        owner=owner,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    org_id: UUID | Unset = UNSET,
    reason: ListAdminDeletedSitesReason | Unset = UNSET,
    within_days: int | Unset = UNSET,
    owner: ListAdminDeletedSitesOwner | Unset = ListAdminDeletedSitesOwner.ALL,
) -> Response[DeletedSitePage | Error]:
    """List deleted sites across every organization.

     The staff view of everything that has been deleted, newest first, optionally filtered to one org or
    one reason. Staff see `abuse` removals as restorable; a customer does not.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        reason (ListAdminDeletedSitesReason | Unset):
        within_days (int | Unset):
        owner (ListAdminDeletedSitesOwner | Unset):  Default: ListAdminDeletedSitesOwner.ALL.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DeletedSitePage | Error]
    """

    kwargs = _get_kwargs(
        cursor=cursor,
        limit=limit,
        org_id=org_id,
        reason=reason,
        within_days=within_days,
        owner=owner,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    org_id: UUID | Unset = UNSET,
    reason: ListAdminDeletedSitesReason | Unset = UNSET,
    within_days: int | Unset = UNSET,
    owner: ListAdminDeletedSitesOwner | Unset = ListAdminDeletedSitesOwner.ALL,
) -> DeletedSitePage | Error | None:
    """List deleted sites across every organization.

     The staff view of everything that has been deleted, newest first, optionally filtered to one org or
    one reason. Staff see `abuse` removals as restorable; a customer does not.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        reason (ListAdminDeletedSitesReason | Unset):
        within_days (int | Unset):
        owner (ListAdminDeletedSitesOwner | Unset):  Default: ListAdminDeletedSitesOwner.ALL.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DeletedSitePage | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            cursor=cursor,
            limit=limit,
            org_id=org_id,
            reason=reason,
            within_days=within_days,
            owner=owner,
        )
    ).parsed
