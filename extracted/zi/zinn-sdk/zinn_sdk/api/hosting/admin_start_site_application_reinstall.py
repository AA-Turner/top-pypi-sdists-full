from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_application_reinstall_start import SiteApplicationReinstallStart
from ...models.staff_site_application_reinstall_request import StaffSiteApplicationReinstallRequest
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: StaffSiteApplicationReinstallRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/sites/{site_id}/application-reinstall".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteApplicationReinstallStart | None:
    if response.status_code == 202:
        response_202 = SiteApplicationReinstallStart.from_dict(response.json())

        return response_202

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
) -> Response[Error | SiteApplicationReinstallStart]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient,
    body: StaffSiteApplicationReinstallRequest,
) -> Response[Error | SiteApplicationReinstallStart]:
    """Staff reinstall of a site's PHP application, after backing it up.

     **Staff only** (`sites.restart`), audit-logged with the stated `reason` on a staff-only row. Exactly
    the customer's `startSiteApplicationReinstall` otherwise: the same typed domain, the same backups,
    the same workflow.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (StaffSiteApplicationReinstallRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteApplicationReinstallStart]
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
    client: AuthenticatedClient,
    body: StaffSiteApplicationReinstallRequest,
) -> Error | SiteApplicationReinstallStart | None:
    """Staff reinstall of a site's PHP application, after backing it up.

     **Staff only** (`sites.restart`), audit-logged with the stated `reason` on a staff-only row. Exactly
    the customer's `startSiteApplicationReinstall` otherwise: the same typed domain, the same backups,
    the same workflow.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (StaffSiteApplicationReinstallRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteApplicationReinstallStart
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient,
    body: StaffSiteApplicationReinstallRequest,
) -> Response[Error | SiteApplicationReinstallStart]:
    """Staff reinstall of a site's PHP application, after backing it up.

     **Staff only** (`sites.restart`), audit-logged with the stated `reason` on a staff-only row. Exactly
    the customer's `startSiteApplicationReinstall` otherwise: the same typed domain, the same backups,
    the same workflow.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (StaffSiteApplicationReinstallRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteApplicationReinstallStart]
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
    client: AuthenticatedClient,
    body: StaffSiteApplicationReinstallRequest,
) -> Error | SiteApplicationReinstallStart | None:
    """Staff reinstall of a site's PHP application, after backing it up.

     **Staff only** (`sites.restart`), audit-logged with the stated `reason` on a staff-only row. Exactly
    the customer's `startSiteApplicationReinstall` otherwise: the same typed domain, the same backups,
    the same workflow.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (StaffSiteApplicationReinstallRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteApplicationReinstallStart
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
