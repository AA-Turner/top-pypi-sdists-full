from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_site_object_storage_limit import AdminSiteObjectStorageLimit
from ...models.error import Error
from ...models.set_site_object_storage_limit_body import SetSiteObjectStorageLimitBody
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: SetSiteObjectStorageLimitBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/admin/sites/{site_id}/object-storage-limit".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminSiteObjectStorageLimit | Error | None:
    if response.status_code == 200:
        response_200 = AdminSiteObjectStorageLimit.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AdminSiteObjectStorageLimit | Error]:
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
    body: SetSiteObjectStorageLimitBody,
) -> Response[AdminSiteObjectStorageLimit | Error]:
    """Override one site's object-storage allowance (staff, audit-logged).

     Replaces the plan's allowance for this site only, until cleared. A reason is required and the change
    writes an audit row (`hosting.object_storage_limit.set`). A lower limit never deletes anything: at
    100% new files stay on the site's own disk. Applied at the next daily measurement. Requires staff +
    `billing.entitlement.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SetSiteObjectStorageLimitBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminSiteObjectStorageLimit | Error]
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
    body: SetSiteObjectStorageLimitBody,
) -> AdminSiteObjectStorageLimit | Error | None:
    """Override one site's object-storage allowance (staff, audit-logged).

     Replaces the plan's allowance for this site only, until cleared. A reason is required and the change
    writes an audit row (`hosting.object_storage_limit.set`). A lower limit never deletes anything: at
    100% new files stay on the site's own disk. Applied at the next daily measurement. Requires staff +
    `billing.entitlement.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SetSiteObjectStorageLimitBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminSiteObjectStorageLimit | Error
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
    body: SetSiteObjectStorageLimitBody,
) -> Response[AdminSiteObjectStorageLimit | Error]:
    """Override one site's object-storage allowance (staff, audit-logged).

     Replaces the plan's allowance for this site only, until cleared. A reason is required and the change
    writes an audit row (`hosting.object_storage_limit.set`). A lower limit never deletes anything: at
    100% new files stay on the site's own disk. Applied at the next daily measurement. Requires staff +
    `billing.entitlement.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SetSiteObjectStorageLimitBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminSiteObjectStorageLimit | Error]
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
    body: SetSiteObjectStorageLimitBody,
) -> AdminSiteObjectStorageLimit | Error | None:
    """Override one site's object-storage allowance (staff, audit-logged).

     Replaces the plan's allowance for this site only, until cleared. A reason is required and the change
    writes an audit row (`hosting.object_storage_limit.set`). A lower limit never deletes anything: at
    100% new files stay on the site's own disk. Applied at the next daily measurement. Requires staff +
    `billing.entitlement.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SetSiteObjectStorageLimitBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminSiteObjectStorageLimit | Error
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
