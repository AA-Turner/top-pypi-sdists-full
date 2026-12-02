from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_delegated_access_response_200 import ListDelegatedAccessResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    org_id: UUID,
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
        "url": "/v1/orgs/{org_id}/delegated-access".format(
            org_id=quote(str(org_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListDelegatedAccessResponse200 | None:
    if response.status_code == 200:
        response_200 = ListDelegatedAccessResponse200.from_dict(response.json())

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
) -> Response[Error | ListDelegatedAccessResponse200]:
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
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[Error | ListDelegatedAccessResponse200]:
    """Everybody this organisation has shared sites with, one row per person.

     Delegated access, seen from the person rather than from the site (W43-96, docs/736). One row per
    person — an address that has been invited and not yet accepted is a person too — with every site
    they hold, the role on each, and when they were invited, accepted and were last active. Paged over
    PEOPLE, keyset on the address, so a freelancer holding forty sites is one row and never split across
    a page boundary.

    Lapsed grants (past their end date, not revoked) are listed with `status: expired`; revoked ones are
    not — they are history, and a site's own collaborator list keeps them. `last_active_at` is the last
    request the person made while a grant was live, stamped at most every five minutes; null means they
    have not used the access since it shipped.

    Requires `sites.collaborators.manage` in the organisation. An organisation outside the caller's
    scope, and one they can see without that key, both answer `404`.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListDelegatedAccessResponse200]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        cursor=cursor,
        limit=limit,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Error | ListDelegatedAccessResponse200 | None:
    """Everybody this organisation has shared sites with, one row per person.

     Delegated access, seen from the person rather than from the site (W43-96, docs/736). One row per
    person — an address that has been invited and not yet accepted is a person too — with every site
    they hold, the role on each, and when they were invited, accepted and were last active. Paged over
    PEOPLE, keyset on the address, so a freelancer holding forty sites is one row and never split across
    a page boundary.

    Lapsed grants (past their end date, not revoked) are listed with `status: expired`; revoked ones are
    not — they are history, and a site's own collaborator list keeps them. `last_active_at` is the last
    request the person made while a grant was live, stamped at most every five minutes; null means they
    have not used the access since it shipped.

    Requires `sites.collaborators.manage` in the organisation. An organisation outside the caller's
    scope, and one they can see without that key, both answer `404`.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListDelegatedAccessResponse200
    """

    return sync_detailed(
        org_id=org_id,
        client=client,
        cursor=cursor,
        limit=limit,
    ).parsed


async def asyncio_detailed(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[Error | ListDelegatedAccessResponse200]:
    """Everybody this organisation has shared sites with, one row per person.

     Delegated access, seen from the person rather than from the site (W43-96, docs/736). One row per
    person — an address that has been invited and not yet accepted is a person too — with every site
    they hold, the role on each, and when they were invited, accepted and were last active. Paged over
    PEOPLE, keyset on the address, so a freelancer holding forty sites is one row and never split across
    a page boundary.

    Lapsed grants (past their end date, not revoked) are listed with `status: expired`; revoked ones are
    not — they are history, and a site's own collaborator list keeps them. `last_active_at` is the last
    request the person made while a grant was live, stamped at most every five minutes; null means they
    have not used the access since it shipped.

    Requires `sites.collaborators.manage` in the organisation. An organisation outside the caller's
    scope, and one they can see without that key, both answer `404`.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListDelegatedAccessResponse200]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        cursor=cursor,
        limit=limit,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Error | ListDelegatedAccessResponse200 | None:
    """Everybody this organisation has shared sites with, one row per person.

     Delegated access, seen from the person rather than from the site (W43-96, docs/736). One row per
    person — an address that has been invited and not yet accepted is a person too — with every site
    they hold, the role on each, and when they were invited, accepted and were last active. Paged over
    PEOPLE, keyset on the address, so a freelancer holding forty sites is one row and never split across
    a page boundary.

    Lapsed grants (past their end date, not revoked) are listed with `status: expired`; revoked ones are
    not — they are history, and a site's own collaborator list keeps them. `last_active_at` is the last
    request the person made while a grant was live, stamped at most every five minutes; null means they
    have not used the access since it shipped.

    Requires `sites.collaborators.manage` in the organisation. An organisation outside the caller's
    scope, and one they can see without that key, both answer `404`.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListDelegatedAccessResponse200
    """

    return (
        await asyncio_detailed(
            org_id=org_id,
            client=client,
            cursor=cursor,
            limit=limit,
        )
    ).parsed
