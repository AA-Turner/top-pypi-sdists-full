from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_site_collaborators_response_200 import ListSiteCollaboratorsResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    site_id: UUID,
    *,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["cursor"] = cursor

    params["limit"] = limit

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/collaborators".format(
            site_id=quote(str(site_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListSiteCollaboratorsResponse200 | None:
    if response.status_code == 200:
        response_200 = ListSiteCollaboratorsResponse200.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ListSiteCollaboratorsResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[Error | ListSiteCollaboratorsResponse200]:
    """Who this site is shared with.

     Per-site collaborators — one person's access to ONE site, rather than to the whole organisation.
    Every grant on this site, newest first, live and lapsed alike: a revoked grant is kept because *"who
    could reach this site in March"* is the question an incident asks, and a deleted row cannot answer
    it.

    ⛔ Read and write share the `sites.collaborators.manage` permission. The list is the access-control
    state of the site — who else is in it, at what level, and why — and that is an account owner's
    business rather than a developer's. Among the customer roles only `owner` holds the key; `dev`
    deliberately does not, because a developer who could grant site access could grant it to themselves
    on a site they were never given.

    A site outside the caller's scope, and a site they can see but may not administer, both answer
    `404`. Same code, two reasons: a `403` on the second would tell a developer that a collaborator list
    exists on their client's site, and a `403` on the first is an existence oracle.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListSiteCollaboratorsResponse200]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        cursor=cursor,
        limit=limit,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Error | ListSiteCollaboratorsResponse200 | None:
    """Who this site is shared with.

     Per-site collaborators — one person's access to ONE site, rather than to the whole organisation.
    Every grant on this site, newest first, live and lapsed alike: a revoked grant is kept because *"who
    could reach this site in March"* is the question an incident asks, and a deleted row cannot answer
    it.

    ⛔ Read and write share the `sites.collaborators.manage` permission. The list is the access-control
    state of the site — who else is in it, at what level, and why — and that is an account owner's
    business rather than a developer's. Among the customer roles only `owner` holds the key; `dev`
    deliberately does not, because a developer who could grant site access could grant it to themselves
    on a site they were never given.

    A site outside the caller's scope, and a site they can see but may not administer, both answer
    `404`. Same code, two reasons: a `403` on the second would tell a developer that a collaborator list
    exists on their client's site, and a `403` on the first is an existence oracle.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListSiteCollaboratorsResponse200
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
        cursor=cursor,
        limit=limit,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[Error | ListSiteCollaboratorsResponse200]:
    """Who this site is shared with.

     Per-site collaborators — one person's access to ONE site, rather than to the whole organisation.
    Every grant on this site, newest first, live and lapsed alike: a revoked grant is kept because *"who
    could reach this site in March"* is the question an incident asks, and a deleted row cannot answer
    it.

    ⛔ Read and write share the `sites.collaborators.manage` permission. The list is the access-control
    state of the site — who else is in it, at what level, and why — and that is an account owner's
    business rather than a developer's. Among the customer roles only `owner` holds the key; `dev`
    deliberately does not, because a developer who could grant site access could grant it to themselves
    on a site they were never given.

    A site outside the caller's scope, and a site they can see but may not administer, both answer
    `404`. Same code, two reasons: a `403` on the second would tell a developer that a collaborator list
    exists on their client's site, and a `403` on the first is an existence oracle.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListSiteCollaboratorsResponse200]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        cursor=cursor,
        limit=limit,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Error | ListSiteCollaboratorsResponse200 | None:
    """Who this site is shared with.

     Per-site collaborators — one person's access to ONE site, rather than to the whole organisation.
    Every grant on this site, newest first, live and lapsed alike: a revoked grant is kept because *"who
    could reach this site in March"* is the question an incident asks, and a deleted row cannot answer
    it.

    ⛔ Read and write share the `sites.collaborators.manage` permission. The list is the access-control
    state of the site — who else is in it, at what level, and why — and that is an account owner's
    business rather than a developer's. Among the customer roles only `owner` holds the key; `dev`
    deliberately does not, because a developer who could grant site access could grant it to themselves
    on a site they were never given.

    A site outside the caller's scope, and a site they can see but may not administer, both answer
    `404`. Same code, two reasons: a `403` on the second would tell a developer that a collaborator list
    exists on their client's site, and a `403` on the first is an existence oracle.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListSiteCollaboratorsResponse200
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            cursor=cursor,
            limit=limit,
        )
    ).parsed
