from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.adjust_admin_domain_vetting_credits_body import AdjustAdminDomainVettingCreditsBody
from ...models.admin_domain_vetting_org import AdminDomainVettingOrg
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    org_id: UUID,
    *,
    body: AdjustAdminDomainVettingCreditsBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/domain-vetting/orgs/{org_id}/credits".format(
            org_id=quote(str(org_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminDomainVettingOrg | Error | None:
    if response.status_code == 200:
        response_200 = AdminDomainVettingOrg.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = Error.from_dict(response.json())

        return response_400

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AdminDomainVettingOrg | Error]:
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
    body: AdjustAdminDomainVettingCreditsBody,
) -> Response[AdminDomainVettingOrg | Error]:
    """Add or take away report credits, with a reason (staff, audit-logged).

     The one staff action that changes a customer's credits. Never below zero (`422`). Requires staff +
    `billing.entitlement.manage`.

    Args:
        org_id (UUID):
        body (AdjustAdminDomainVettingCreditsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminDomainVettingOrg | Error]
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
    body: AdjustAdminDomainVettingCreditsBody,
) -> AdminDomainVettingOrg | Error | None:
    """Add or take away report credits, with a reason (staff, audit-logged).

     The one staff action that changes a customer's credits. Never below zero (`422`). Requires staff +
    `billing.entitlement.manage`.

    Args:
        org_id (UUID):
        body (AdjustAdminDomainVettingCreditsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminDomainVettingOrg | Error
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
    body: AdjustAdminDomainVettingCreditsBody,
) -> Response[AdminDomainVettingOrg | Error]:
    """Add or take away report credits, with a reason (staff, audit-logged).

     The one staff action that changes a customer's credits. Never below zero (`422`). Requires staff +
    `billing.entitlement.manage`.

    Args:
        org_id (UUID):
        body (AdjustAdminDomainVettingCreditsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminDomainVettingOrg | Error]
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
    body: AdjustAdminDomainVettingCreditsBody,
) -> AdminDomainVettingOrg | Error | None:
    """Add or take away report credits, with a reason (staff, audit-logged).

     The one staff action that changes a customer's credits. Never below zero (`422`). Requires staff +
    `billing.entitlement.manage`.

    Args:
        org_id (UUID):
        body (AdjustAdminDomainVettingCreditsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminDomainVettingOrg | Error
    """

    return (
        await asyncio_detailed(
            org_id=org_id,
            client=client,
            body=body,
        )
    ).parsed
