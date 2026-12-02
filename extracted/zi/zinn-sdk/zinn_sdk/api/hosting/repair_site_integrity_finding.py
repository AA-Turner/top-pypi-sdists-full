from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_integrity_finding import SiteIntegrityFinding
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    finding_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/plugin-guard/integrity/{finding_id}/repair".format(
            site_id=quote(str(site_id), safe=""),
            finding_id=quote(str(finding_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteIntegrityFinding | None:
    if response.status_code == 202:
        response_202 = SiteIntegrityFinding.from_dict(response.json())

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SiteIntegrityFinding]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    site_id: UUID,
    finding_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteIntegrityFinding]:
    """Repair a site integrity finding now (re-install WordPress core files, quarantine unknown core files,
    put the site address back, or for an intrusion finding move the malware files to quarantine, demote
    the rogue administrators or remove the attacker hooks).

     L06 s1014 (docs/1027 §6). Runs in the background (202); the finding's state changes when it is done.
    Core files are re-installed at the site's OWN WordPress version, never wp-content. Requires
    `sites.panel_access`. Audit-logged as `site.integrity.repair_requested`.

    Args:
        site_id (UUID):
        finding_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteIntegrityFinding]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        finding_id=finding_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    finding_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SiteIntegrityFinding | None:
    """Repair a site integrity finding now (re-install WordPress core files, quarantine unknown core files,
    put the site address back, or for an intrusion finding move the malware files to quarantine, demote
    the rogue administrators or remove the attacker hooks).

     L06 s1014 (docs/1027 §6). Runs in the background (202); the finding's state changes when it is done.
    Core files are re-installed at the site's OWN WordPress version, never wp-content. Requires
    `sites.panel_access`. Audit-logged as `site.integrity.repair_requested`.

    Args:
        site_id (UUID):
        finding_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteIntegrityFinding
    """

    return sync_detailed(
        site_id=site_id,
        finding_id=finding_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    finding_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteIntegrityFinding]:
    """Repair a site integrity finding now (re-install WordPress core files, quarantine unknown core files,
    put the site address back, or for an intrusion finding move the malware files to quarantine, demote
    the rogue administrators or remove the attacker hooks).

     L06 s1014 (docs/1027 §6). Runs in the background (202); the finding's state changes when it is done.
    Core files are re-installed at the site's OWN WordPress version, never wp-content. Requires
    `sites.panel_access`. Audit-logged as `site.integrity.repair_requested`.

    Args:
        site_id (UUID):
        finding_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteIntegrityFinding]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        finding_id=finding_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    finding_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SiteIntegrityFinding | None:
    """Repair a site integrity finding now (re-install WordPress core files, quarantine unknown core files,
    put the site address back, or for an intrusion finding move the malware files to quarantine, demote
    the rogue administrators or remove the attacker hooks).

     L06 s1014 (docs/1027 §6). Runs in the background (202); the finding's state changes when it is done.
    Core files are re-installed at the site's OWN WordPress version, never wp-content. Requires
    `sites.panel_access`. Audit-logged as `site.integrity.repair_requested`.

    Args:
        site_id (UUID):
        finding_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteIntegrityFinding
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            finding_id=finding_id,
            client=client,
        )
    ).parsed
