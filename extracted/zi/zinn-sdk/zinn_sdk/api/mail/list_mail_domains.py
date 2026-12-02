from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.mail_domain_list import MailDomainList
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    org_id: UUID | Unset = UNSET,
    q: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["cursor"] = cursor

    params["limit"] = limit

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params["q"] = q

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/mail/domains",
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | MailDomainList | None:
    if response.status_code == 200:
        response_200 = MailDomainList.from_dict(response.json())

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
) -> Response[Error | MailDomainList]:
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
    q: str | Unset = UNSET,
) -> Response[Error | MailDomainList]:
    """Every domain the organization could have email on, searchable.

     The mail domain directory behind the `/mail` screen's domain picker (MAILUX, owner 2026-10-27: *"we
    should have emails tied to domains on here … and no search option at all to find the one you're
    looking for"*). One row per hostname, the union of: domains registered with us, connected to us or
    transferring in; every live site's primary domain; and every domain that already has an email
    service. Each row carries the service on it (or `null`) and whether email can be set up there at
    all, with the reason when it cannot (a hostname on our own platform domain — a preview or staging
    address — never takes mail).

    **Searched and paged on the server** (`q`, `cursor`, `limit`): an account with thousands of domains
    never loads them all. Ordered by hostname; the cursor is the last hostname returned. A site's extra
    alias hostnames are not listed (set mail up on the domain itself). Requires `mail.view`; RLS-scoped.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        q (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MailDomainList]
    """

    kwargs = _get_kwargs(
        cursor=cursor,
        limit=limit,
        org_id=org_id,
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
    q: str | Unset = UNSET,
) -> Error | MailDomainList | None:
    """Every domain the organization could have email on, searchable.

     The mail domain directory behind the `/mail` screen's domain picker (MAILUX, owner 2026-10-27: *"we
    should have emails tied to domains on here … and no search option at all to find the one you're
    looking for"*). One row per hostname, the union of: domains registered with us, connected to us or
    transferring in; every live site's primary domain; and every domain that already has an email
    service. Each row carries the service on it (or `null`) and whether email can be set up there at
    all, with the reason when it cannot (a hostname on our own platform domain — a preview or staging
    address — never takes mail).

    **Searched and paged on the server** (`q`, `cursor`, `limit`): an account with thousands of domains
    never loads them all. Ordered by hostname; the cursor is the last hostname returned. A site's extra
    alias hostnames are not listed (set mail up on the domain itself). Requires `mail.view`; RLS-scoped.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        q (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MailDomainList
    """

    return sync_detailed(
        client=client,
        cursor=cursor,
        limit=limit,
        org_id=org_id,
        q=q,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    org_id: UUID | Unset = UNSET,
    q: str | Unset = UNSET,
) -> Response[Error | MailDomainList]:
    """Every domain the organization could have email on, searchable.

     The mail domain directory behind the `/mail` screen's domain picker (MAILUX, owner 2026-10-27: *"we
    should have emails tied to domains on here … and no search option at all to find the one you're
    looking for"*). One row per hostname, the union of: domains registered with us, connected to us or
    transferring in; every live site's primary domain; and every domain that already has an email
    service. Each row carries the service on it (or `null`) and whether email can be set up there at
    all, with the reason when it cannot (a hostname on our own platform domain — a preview or staging
    address — never takes mail).

    **Searched and paged on the server** (`q`, `cursor`, `limit`): an account with thousands of domains
    never loads them all. Ordered by hostname; the cursor is the last hostname returned. A site's extra
    alias hostnames are not listed (set mail up on the domain itself). Requires `mail.view`; RLS-scoped.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        q (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MailDomainList]
    """

    kwargs = _get_kwargs(
        cursor=cursor,
        limit=limit,
        org_id=org_id,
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
    q: str | Unset = UNSET,
) -> Error | MailDomainList | None:
    """Every domain the organization could have email on, searchable.

     The mail domain directory behind the `/mail` screen's domain picker (MAILUX, owner 2026-10-27: *"we
    should have emails tied to domains on here … and no search option at all to find the one you're
    looking for"*). One row per hostname, the union of: domains registered with us, connected to us or
    transferring in; every live site's primary domain; and every domain that already has an email
    service. Each row carries the service on it (or `null`) and whether email can be set up there at
    all, with the reason when it cannot (a hostname on our own platform domain — a preview or staging
    address — never takes mail).

    **Searched and paged on the server** (`q`, `cursor`, `limit`): an account with thousands of domains
    never loads them all. Ordered by hostname; the cursor is the last hostname returned. A site's extra
    alias hostnames are not listed (set mail up on the domain itself). Requires `mail.view`; RLS-scoped.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        q (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MailDomainList
    """

    return (
        await asyncio_detailed(
            client=client,
            cursor=cursor,
            limit=limit,
            org_id=org_id,
            q=q,
        )
    ).parsed
