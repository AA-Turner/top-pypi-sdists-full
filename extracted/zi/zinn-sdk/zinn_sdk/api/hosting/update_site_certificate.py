from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_certificate_status import SiteCertificateStatus
from ...models.site_certificate_update import SiteCertificateUpdate
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: SiteCertificateUpdate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/sites/{site_id}/certificate".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteCertificateStatus | None:
    if response.status_code == 200:
        response_200 = SiteCertificateStatus.from_dict(response.json())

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
) -> Response[Error | SiteCertificateStatus]:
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
    body: SiteCertificateUpdate,
) -> Response[Error | SiteCertificateStatus]:
    """Change the site's "Always use HTTPS" (HSTS) switch.

     P4-018, owner answer A074. Saves the switch and starts the write to the site's server; the header is
    only sent while the site's own certificate is in date, so turning it on for a site whose HTTPS is
    not working yet sends nothing until it is. Needs `sites.panel_access`. Audit-logged. P6e-014: also
    takes the policy the header sends (`max-age`, `includeSubDomains`, `preload`), and the same write
    carries the switch and policy to a CDN edge that writes its own header, on a zone the site owns.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteCertificateUpdate): The settings a customer may change on the certificate card:
            the HSTS switch (P4-018) and the policy it sends (P6e-014). An omitted policy field keeps
            the current value. A `max-age` outside the offered choices, or `preload` without
            `includeSubDomains` and a year, is refused with 422.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteCertificateStatus]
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
    body: SiteCertificateUpdate,
) -> Error | SiteCertificateStatus | None:
    """Change the site's "Always use HTTPS" (HSTS) switch.

     P4-018, owner answer A074. Saves the switch and starts the write to the site's server; the header is
    only sent while the site's own certificate is in date, so turning it on for a site whose HTTPS is
    not working yet sends nothing until it is. Needs `sites.panel_access`. Audit-logged. P6e-014: also
    takes the policy the header sends (`max-age`, `includeSubDomains`, `preload`), and the same write
    carries the switch and policy to a CDN edge that writes its own header, on a zone the site owns.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteCertificateUpdate): The settings a customer may change on the certificate card:
            the HSTS switch (P4-018) and the policy it sends (P6e-014). An omitted policy field keeps
            the current value. A `max-age` outside the offered choices, or `preload` without
            `includeSubDomains` and a year, is refused with 422.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteCertificateStatus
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
    body: SiteCertificateUpdate,
) -> Response[Error | SiteCertificateStatus]:
    """Change the site's "Always use HTTPS" (HSTS) switch.

     P4-018, owner answer A074. Saves the switch and starts the write to the site's server; the header is
    only sent while the site's own certificate is in date, so turning it on for a site whose HTTPS is
    not working yet sends nothing until it is. Needs `sites.panel_access`. Audit-logged. P6e-014: also
    takes the policy the header sends (`max-age`, `includeSubDomains`, `preload`), and the same write
    carries the switch and policy to a CDN edge that writes its own header, on a zone the site owns.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteCertificateUpdate): The settings a customer may change on the certificate card:
            the HSTS switch (P4-018) and the policy it sends (P6e-014). An omitted policy field keeps
            the current value. A `max-age` outside the offered choices, or `preload` without
            `includeSubDomains` and a year, is refused with 422.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteCertificateStatus]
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
    body: SiteCertificateUpdate,
) -> Error | SiteCertificateStatus | None:
    """Change the site's "Always use HTTPS" (HSTS) switch.

     P4-018, owner answer A074. Saves the switch and starts the write to the site's server; the header is
    only sent while the site's own certificate is in date, so turning it on for a site whose HTTPS is
    not working yet sends nothing until it is. Needs `sites.panel_access`. Audit-logged. P6e-014: also
    takes the policy the header sends (`max-age`, `includeSubDomains`, `preload`), and the same write
    carries the switch and policy to a CDN edge that writes its own header, on a zone the site owns.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteCertificateUpdate): The settings a customer may change on the certificate card:
            the HSTS switch (P4-018) and the policy it sends (P6e-014). An omitted policy field keeps
            the current value. A `max-age` outside the offered choices, or `preload` without
            `includeSubDomains` and a year, is refused with 422.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteCertificateStatus
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
