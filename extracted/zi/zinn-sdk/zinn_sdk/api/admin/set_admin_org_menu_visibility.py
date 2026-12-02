from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.org_menu_visibility import OrgMenuVisibility
from ...models.org_menu_visibility_update import OrgMenuVisibilityUpdate
from ...types import Response


def _get_kwargs(
    org_id: UUID,
    *,
    body: OrgMenuVisibilityUpdate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/admin/orgs/{org_id}/menu-visibility".format(
            org_id=quote(str(org_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | OrgMenuVisibility | None:
    if response.status_code == 200:
        response_200 = OrgMenuVisibility.from_dict(response.json())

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
) -> Response[Error | OrgMenuVisibility]:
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
    body: OrgMenuVisibilityUpdate,
) -> Response[Error | OrgMenuVisibility]:
    """Hide dashboard menu sections for one organization (staff, audit-logged).

     s1014 BHW (owner, 2026-10-29): a demo account for an outside reviewer must look like a plain buyer's
    account with no marketplace, seller, reseller or agency entries. Replaces the whole set; an empty
    list restores the normal menu. ⛔ Presentation only — it hides menu entries, never access: every
    endpoint keeps its own permission check. `reason` is mandatory and audit-logged
    (`org.menu_visibility_set`) with the acting staff user. Requires staff `billing.entitlement.manage`.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (OrgMenuVisibilityUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | OrgMenuVisibility]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: OrgMenuVisibilityUpdate,
) -> Error | OrgMenuVisibility | None:
    """Hide dashboard menu sections for one organization (staff, audit-logged).

     s1014 BHW (owner, 2026-10-29): a demo account for an outside reviewer must look like a plain buyer's
    account with no marketplace, seller, reseller or agency entries. Replaces the whole set; an empty
    list restores the normal menu. ⛔ Presentation only — it hides menu entries, never access: every
    endpoint keeps its own permission check. `reason` is mandatory and audit-logged
    (`org.menu_visibility_set`) with the acting staff user. Requires staff `billing.entitlement.manage`.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (OrgMenuVisibilityUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | OrgMenuVisibility
    """

    return sync_detailed(
        org_id=org_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: OrgMenuVisibilityUpdate,
) -> Response[Error | OrgMenuVisibility]:
    """Hide dashboard menu sections for one organization (staff, audit-logged).

     s1014 BHW (owner, 2026-10-29): a demo account for an outside reviewer must look like a plain buyer's
    account with no marketplace, seller, reseller or agency entries. Replaces the whole set; an empty
    list restores the normal menu. ⛔ Presentation only — it hides menu entries, never access: every
    endpoint keeps its own permission check. `reason` is mandatory and audit-logged
    (`org.menu_visibility_set`) with the acting staff user. Requires staff `billing.entitlement.manage`.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (OrgMenuVisibilityUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | OrgMenuVisibility]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: OrgMenuVisibilityUpdate,
) -> Error | OrgMenuVisibility | None:
    """Hide dashboard menu sections for one organization (staff, audit-logged).

     s1014 BHW (owner, 2026-10-29): a demo account for an outside reviewer must look like a plain buyer's
    account with no marketplace, seller, reseller or agency entries. Replaces the whole set; an empty
    list restores the normal menu. ⛔ Presentation only — it hides menu entries, never access: every
    endpoint keeps its own permission check. `reason` is mandatory and audit-logged
    (`org.menu_visibility_set`) with the acting staff user. Requires staff `billing.entitlement.manage`.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (OrgMenuVisibilityUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | OrgMenuVisibility
    """

    return (
        await asyncio_detailed(
            org_id=org_id,
            client=client,
            body=body,
        )
    ).parsed
