from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_visibility_envelope import AdminVisibilityEnvelope
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    org_id: UUID,
    *,
    limit: int | Unset = 50,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["limit"] = limit

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/customers/{org_id}/deploys".format(
            org_id=quote(str(org_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminVisibilityEnvelope | Error | None:
    if response.status_code == 200:
        response_200 = AdminVisibilityEnvelope.from_dict(response.json())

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
) -> Response[AdminVisibilityEnvelope | Error]:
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
    limit: int | Unset = 50,
) -> Response[AdminVisibilityEnvelope | Error]:
    """Every deploy this customer has run, across all their sites (staff).

     ⚖️ Owner ruling 2026-09-01 — *no feature can be hidden from us*. The customer's own deploy panel is
    **per site** and RLS-confined, so "show me everything this account has deployed" is a question only
    this endpoint can answer.

    Requires staff + `customer.view`; the deploy rows themselves are gated on `sites.view`, and a
    principal without it gets `status: forbidden` for that source — **not** an empty list. Read on the
    privileged bootstrap connection, because a staff principal is outside the customer's subtree and the
    RLS-confined path would return a **blind zero** indistinguishable from "this customer has never
    deployed".

    Every read is audit-logged (`admin.customer.visibility.deploys`) and the recent such rows come back
    in `recent_views`.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminVisibilityEnvelope | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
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
    limit: int | Unset = 50,
) -> AdminVisibilityEnvelope | Error | None:
    """Every deploy this customer has run, across all their sites (staff).

     ⚖️ Owner ruling 2026-09-01 — *no feature can be hidden from us*. The customer's own deploy panel is
    **per site** and RLS-confined, so "show me everything this account has deployed" is a question only
    this endpoint can answer.

    Requires staff + `customer.view`; the deploy rows themselves are gated on `sites.view`, and a
    principal without it gets `status: forbidden` for that source — **not** an empty list. Read on the
    privileged bootstrap connection, because a staff principal is outside the customer's subtree and the
    RLS-confined path would return a **blind zero** indistinguishable from "this customer has never
    deployed".

    Every read is audit-logged (`admin.customer.visibility.deploys`) and the recent such rows come back
    in `recent_views`.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminVisibilityEnvelope | Error
    """

    return sync_detailed(
        org_id=org_id,
        client=client,
        limit=limit,
    ).parsed


async def asyncio_detailed(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    limit: int | Unset = 50,
) -> Response[AdminVisibilityEnvelope | Error]:
    """Every deploy this customer has run, across all their sites (staff).

     ⚖️ Owner ruling 2026-09-01 — *no feature can be hidden from us*. The customer's own deploy panel is
    **per site** and RLS-confined, so "show me everything this account has deployed" is a question only
    this endpoint can answer.

    Requires staff + `customer.view`; the deploy rows themselves are gated on `sites.view`, and a
    principal without it gets `status: forbidden` for that source — **not** an empty list. Read on the
    privileged bootstrap connection, because a staff principal is outside the customer's subtree and the
    RLS-confined path would return a **blind zero** indistinguishable from "this customer has never
    deployed".

    Every read is audit-logged (`admin.customer.visibility.deploys`) and the recent such rows come back
    in `recent_views`.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminVisibilityEnvelope | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        limit=limit,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    limit: int | Unset = 50,
) -> AdminVisibilityEnvelope | Error | None:
    """Every deploy this customer has run, across all their sites (staff).

     ⚖️ Owner ruling 2026-09-01 — *no feature can be hidden from us*. The customer's own deploy panel is
    **per site** and RLS-confined, so "show me everything this account has deployed" is a question only
    this endpoint can answer.

    Requires staff + `customer.view`; the deploy rows themselves are gated on `sites.view`, and a
    principal without it gets `status: forbidden` for that source — **not** an empty list. Read on the
    privileged bootstrap connection, because a staff principal is outside the customer's subtree and the
    RLS-confined path would return a **blind zero** indistinguishable from "this customer has never
    deployed".

    Every read is audit-logged (`admin.customer.visibility.deploys`) and the recent such rows come back
    in `recent_views`.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminVisibilityEnvelope | Error
    """

    return (
        await asyncio_detailed(
            org_id=org_id,
            client=client,
            limit=limit,
        )
    ).parsed
