from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_site_php_version_update import AdminSitePhpVersionUpdate
from ...models.error import Error
from ...models.site_php_version import SitePhpVersion
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: AdminSitePhpVersionUpdate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/admin/sites/{site_id}/php-version".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SitePhpVersion | None:
    if response.status_code == 202:
        response_202 = SitePhpVersion.from_dict(response.json())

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SitePhpVersion]:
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
    body: AdminSitePhpVersionUpdate,
) -> Response[Error | SitePhpVersion]:
    """Switch one site's PHP version (staff, audited).

     Runs exactly the customer's switch (the product-line check, the machine first, the row second, the
    extension set carried onto the new version), under an org scope set to the site's own org. Every
    attempt writes an audit row (`php_version.admin_set`) with the from/to versions, the reason and the
    outcome, including refusals, because an unconfirmed switch may still have reached the machine.
    Requires staff + `hosting.php.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AdminSitePhpVersionUpdate): A staff switch of one site's PHP version. The customer's
            body plus a mandatory reason, recorded on the audit row.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SitePhpVersion]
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
    body: AdminSitePhpVersionUpdate,
) -> Error | SitePhpVersion | None:
    """Switch one site's PHP version (staff, audited).

     Runs exactly the customer's switch (the product-line check, the machine first, the row second, the
    extension set carried onto the new version), under an org scope set to the site's own org. Every
    attempt writes an audit row (`php_version.admin_set`) with the from/to versions, the reason and the
    outcome, including refusals, because an unconfirmed switch may still have reached the machine.
    Requires staff + `hosting.php.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AdminSitePhpVersionUpdate): A staff switch of one site's PHP version. The customer's
            body plus a mandatory reason, recorded on the audit row.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SitePhpVersion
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
    body: AdminSitePhpVersionUpdate,
) -> Response[Error | SitePhpVersion]:
    """Switch one site's PHP version (staff, audited).

     Runs exactly the customer's switch (the product-line check, the machine first, the row second, the
    extension set carried onto the new version), under an org scope set to the site's own org. Every
    attempt writes an audit row (`php_version.admin_set`) with the from/to versions, the reason and the
    outcome, including refusals, because an unconfirmed switch may still have reached the machine.
    Requires staff + `hosting.php.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AdminSitePhpVersionUpdate): A staff switch of one site's PHP version. The customer's
            body plus a mandatory reason, recorded on the audit row.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SitePhpVersion]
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
    body: AdminSitePhpVersionUpdate,
) -> Error | SitePhpVersion | None:
    """Switch one site's PHP version (staff, audited).

     Runs exactly the customer's switch (the product-line check, the machine first, the row second, the
    extension set carried onto the new version), under an org scope set to the site's own org. Every
    attempt writes an audit row (`php_version.admin_set`) with the from/to versions, the reason and the
    outcome, including refusals, because an unconfirmed switch may still have reached the machine.
    Requires staff + `hosting.php.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AdminSitePhpVersionUpdate): A staff switch of one site's PHP version. The customer's
            body plus a mandatory reason, recorded on the audit row.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SitePhpVersion
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
