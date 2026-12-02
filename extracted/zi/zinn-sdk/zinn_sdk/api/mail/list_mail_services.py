from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.mail_service_list import MailServiceList
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    org_id: UUID | Unset = UNSET,
    fqdn: str | Unset = UNSET,
    site_id: UUID | Unset = UNSET,
    worker_id: UUID | Unset = UNSET,
    compute_server_id: UUID | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["cursor"] = cursor

    params["limit"] = limit

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params["fqdn"] = fqdn

    json_site_id: str | Unset = UNSET
    if not isinstance(site_id, Unset):
        json_site_id = str(site_id)
    params["site_id"] = json_site_id

    json_worker_id: str | Unset = UNSET
    if not isinstance(worker_id, Unset):
        json_worker_id = str(worker_id)
    params["worker_id"] = json_worker_id

    json_compute_server_id: str | Unset = UNSET
    if not isinstance(compute_server_id, Unset):
        json_compute_server_id = str(compute_server_id)
    params["compute_server_id"] = json_compute_server_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/mail/services",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MailServiceList | None:
    if response.status_code == 200:
        response_200 = MailServiceList.from_dict(response.json())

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
) -> Response[Error | MailServiceList]:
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
    fqdn: str | Unset = UNSET,
    site_id: UUID | Unset = UNSET,
    worker_id: UUID | Unset = UNSET,
    compute_server_id: UUID | Unset = UNSET,
) -> Response[Error | MailServiceList]:
    """List the organization's email services.

     Every domain the organization has email on, cursor-paginated and RLS-scoped. Requires `mail.view`.

    ⚖️ **A `deleted` service is not listed** (W43-99, D26270 — owner ruling 2026-09-15: no row that can
    never be actioned). It has no control left, and the row records no deletion date to window on, so it
    is left out rather than shown for a period. `GET /v1/mail/services/{mailServiceId}` still answers
    for it.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        fqdn (str | Unset):
        site_id (UUID | Unset):
        worker_id (UUID | Unset):
        compute_server_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MailServiceList]
    """

    kwargs = _get_kwargs(
        cursor=cursor,
        limit=limit,
        org_id=org_id,
        fqdn=fqdn,
        site_id=site_id,
        worker_id=worker_id,
        compute_server_id=compute_server_id,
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
    fqdn: str | Unset = UNSET,
    site_id: UUID | Unset = UNSET,
    worker_id: UUID | Unset = UNSET,
    compute_server_id: UUID | Unset = UNSET,
) -> Error | MailServiceList | None:
    """List the organization's email services.

     Every domain the organization has email on, cursor-paginated and RLS-scoped. Requires `mail.view`.

    ⚖️ **A `deleted` service is not listed** (W43-99, D26270 — owner ruling 2026-09-15: no row that can
    never be actioned). It has no control left, and the row records no deletion date to window on, so it
    is left out rather than shown for a period. `GET /v1/mail/services/{mailServiceId}` still answers
    for it.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        fqdn (str | Unset):
        site_id (UUID | Unset):
        worker_id (UUID | Unset):
        compute_server_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MailServiceList
    """

    return sync_detailed(
        client=client,
        cursor=cursor,
        limit=limit,
        org_id=org_id,
        fqdn=fqdn,
        site_id=site_id,
        worker_id=worker_id,
        compute_server_id=compute_server_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    org_id: UUID | Unset = UNSET,
    fqdn: str | Unset = UNSET,
    site_id: UUID | Unset = UNSET,
    worker_id: UUID | Unset = UNSET,
    compute_server_id: UUID | Unset = UNSET,
) -> Response[Error | MailServiceList]:
    """List the organization's email services.

     Every domain the organization has email on, cursor-paginated and RLS-scoped. Requires `mail.view`.

    ⚖️ **A `deleted` service is not listed** (W43-99, D26270 — owner ruling 2026-09-15: no row that can
    never be actioned). It has no control left, and the row records no deletion date to window on, so it
    is left out rather than shown for a period. `GET /v1/mail/services/{mailServiceId}` still answers
    for it.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        fqdn (str | Unset):
        site_id (UUID | Unset):
        worker_id (UUID | Unset):
        compute_server_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MailServiceList]
    """

    kwargs = _get_kwargs(
        cursor=cursor,
        limit=limit,
        org_id=org_id,
        fqdn=fqdn,
        site_id=site_id,
        worker_id=worker_id,
        compute_server_id=compute_server_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    org_id: UUID | Unset = UNSET,
    fqdn: str | Unset = UNSET,
    site_id: UUID | Unset = UNSET,
    worker_id: UUID | Unset = UNSET,
    compute_server_id: UUID | Unset = UNSET,
) -> Error | MailServiceList | None:
    """List the organization's email services.

     Every domain the organization has email on, cursor-paginated and RLS-scoped. Requires `mail.view`.

    ⚖️ **A `deleted` service is not listed** (W43-99, D26270 — owner ruling 2026-09-15: no row that can
    never be actioned). It has no control left, and the row records no deletion date to window on, so it
    is left out rather than shown for a period. `GET /v1/mail/services/{mailServiceId}` still answers
    for it.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        fqdn (str | Unset):
        site_id (UUID | Unset):
        worker_id (UUID | Unset):
        compute_server_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MailServiceList
    """

    return (
        await asyncio_detailed(
            client=client,
            cursor=cursor,
            limit=limit,
            org_id=org_id,
            fqdn=fqdn,
            site_id=site_id,
            worker_id=worker_id,
            compute_server_id=compute_server_id,
        )
    ).parsed
