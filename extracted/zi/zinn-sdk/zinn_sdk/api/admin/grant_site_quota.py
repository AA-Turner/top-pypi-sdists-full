from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_site_quota_grant import AdminSiteQuotaGrant
from ...models.admin_site_quota_grant_request import AdminSiteQuotaGrantRequest
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: AdminSiteQuotaGrantRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/sites/{site_id}/quota-grants".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminSiteQuotaGrant | Error | None:
    if response.status_code == 201:
        response_201 = AdminSiteQuotaGrant.from_dict(response.json())

        return response_201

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AdminSiteQuotaGrant | Error]:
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
    body: AdminSiteQuotaGrantRequest,
) -> Response[AdminSiteQuotaGrant | Error]:
    """Give one site extra capacity for free, optionally until a date.

     The owner's ask, verbatim: *"give this x site 1gb more disk space for 48 horus or 1 week for example
    nad it will revert to its old limit after that itmes expires, or leacve it set to unlimted time of
    course."*

    Free, always. It creates **no money event of any kind** — no invoice line, no credit, nothing at
    renewal — because a £0 line is a claim that the customer owes nothing for something, which is a
    false statement rather than an empty one. A reason is required and the action is audit-logged.

    ⛔⛔ On expiry the grant **reverts even if the site is still over the limit**. That is deliberate and
    it is the owner's instruction: a grant that quietly becomes permanent whenever the customer stayed
    over is a grant nobody can ever withdraw.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AdminSiteQuotaGrantRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminSiteQuotaGrant | Error]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdminSiteQuotaGrantRequest,
) -> AdminSiteQuotaGrant | Error | None:
    """Give one site extra capacity for free, optionally until a date.

     The owner's ask, verbatim: *"give this x site 1gb more disk space for 48 horus or 1 week for example
    nad it will revert to its old limit after that itmes expires, or leacve it set to unlimted time of
    course."*

    Free, always. It creates **no money event of any kind** — no invoice line, no credit, nothing at
    renewal — because a £0 line is a claim that the customer owes nothing for something, which is a
    false statement rather than an empty one. A reason is required and the action is audit-logged.

    ⛔⛔ On expiry the grant **reverts even if the site is still over the limit**. That is deliberate and
    it is the owner's instruction: a grant that quietly becomes permanent whenever the customer stayed
    over is a grant nobody can ever withdraw.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AdminSiteQuotaGrantRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminSiteQuotaGrant | Error
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdminSiteQuotaGrantRequest,
) -> Response[AdminSiteQuotaGrant | Error]:
    """Give one site extra capacity for free, optionally until a date.

     The owner's ask, verbatim: *"give this x site 1gb more disk space for 48 horus or 1 week for example
    nad it will revert to its old limit after that itmes expires, or leacve it set to unlimted time of
    course."*

    Free, always. It creates **no money event of any kind** — no invoice line, no credit, nothing at
    renewal — because a £0 line is a claim that the customer owes nothing for something, which is a
    false statement rather than an empty one. A reason is required and the action is audit-logged.

    ⛔⛔ On expiry the grant **reverts even if the site is still over the limit**. That is deliberate and
    it is the owner's instruction: a grant that quietly becomes permanent whenever the customer stayed
    over is a grant nobody can ever withdraw.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AdminSiteQuotaGrantRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminSiteQuotaGrant | Error]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdminSiteQuotaGrantRequest,
) -> AdminSiteQuotaGrant | Error | None:
    """Give one site extra capacity for free, optionally until a date.

     The owner's ask, verbatim: *"give this x site 1gb more disk space for 48 horus or 1 week for example
    nad it will revert to its old limit after that itmes expires, or leacve it set to unlimted time of
    course."*

    Free, always. It creates **no money event of any kind** — no invoice line, no credit, nothing at
    renewal — because a £0 line is a claim that the customer owes nothing for something, which is a
    false statement rather than an empty one. A reason is required and the action is audit-logged.

    ⛔⛔ On expiry the grant **reverts even if the site is still over the limit**. That is deliberate and
    it is the owner's instruction: a grant that quietly becomes permanent whenever the customer stayed
    over is a grant nobody can ever withdraw.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AdminSiteQuotaGrantRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminSiteQuotaGrant | Error
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
