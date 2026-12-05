from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_certificate_status import SiteCertificateStatus
from ...models.site_certificate_upload import SiteCertificateUpload
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: SiteCertificateUpload,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/certificate/upload".format(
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
    if response.status_code == 202:
        response_202 = SiteCertificateStatus.from_dict(response.json())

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
    body: SiteCertificateUpload,
) -> Response[Error | SiteCertificateStatus]:
    """Use your own certificate for this site.

     P4-021, every plan. Validates the certificate (covers every name the site answers to, in date,
    matches the key, chain links), stores the key in the secrets vault, records it as the site's
    certificate and starts the one-site certificate run that installs it on the site's server. The
    previous certificate keeps serving until the new one is installed, so there is no downtime. A
    refusal is 422 with one `details[]` entry, `field: certificate`, whose `code` names what to fix:
    `not_a_certificate`, `not_a_key`, `key_mismatch`, `expired`, `not_yet_valid`, `names_missing`
    (`message` lists the names it does not cover), `chain_incomplete`, `not_served_here` (the site is
    not served from our servers), or `preview_only` (the site answers only on its free preview address,
    which our own certificate already covers; add a domain first). Needs `sites.panel_access`. Audit-
    logged (never the key).

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteCertificateUpload): P4-021. The customer's own certificate, in PEM. The
            certificate must cover every name the site answers to (its domain, the www/apex partner
            and every alias; not our preview address), be inside its validity window, and match the
            private key. `chain` holds the intermediates; a full chain pasted into `certificate` is
            accepted too (the first block is the site's certificate). ⛔ `private_key` (unencrypted
            PEM) is write-only: it is stored in the secrets vault and nowhere else, never returned or
            logged.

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
    body: SiteCertificateUpload,
) -> Error | SiteCertificateStatus | None:
    """Use your own certificate for this site.

     P4-021, every plan. Validates the certificate (covers every name the site answers to, in date,
    matches the key, chain links), stores the key in the secrets vault, records it as the site's
    certificate and starts the one-site certificate run that installs it on the site's server. The
    previous certificate keeps serving until the new one is installed, so there is no downtime. A
    refusal is 422 with one `details[]` entry, `field: certificate`, whose `code` names what to fix:
    `not_a_certificate`, `not_a_key`, `key_mismatch`, `expired`, `not_yet_valid`, `names_missing`
    (`message` lists the names it does not cover), `chain_incomplete`, `not_served_here` (the site is
    not served from our servers), or `preview_only` (the site answers only on its free preview address,
    which our own certificate already covers; add a domain first). Needs `sites.panel_access`. Audit-
    logged (never the key).

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteCertificateUpload): P4-021. The customer's own certificate, in PEM. The
            certificate must cover every name the site answers to (its domain, the www/apex partner
            and every alias; not our preview address), be inside its validity window, and match the
            private key. `chain` holds the intermediates; a full chain pasted into `certificate` is
            accepted too (the first block is the site's certificate). ⛔ `private_key` (unencrypted
            PEM) is write-only: it is stored in the secrets vault and nowhere else, never returned or
            logged.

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
    body: SiteCertificateUpload,
) -> Response[Error | SiteCertificateStatus]:
    """Use your own certificate for this site.

     P4-021, every plan. Validates the certificate (covers every name the site answers to, in date,
    matches the key, chain links), stores the key in the secrets vault, records it as the site's
    certificate and starts the one-site certificate run that installs it on the site's server. The
    previous certificate keeps serving until the new one is installed, so there is no downtime. A
    refusal is 422 with one `details[]` entry, `field: certificate`, whose `code` names what to fix:
    `not_a_certificate`, `not_a_key`, `key_mismatch`, `expired`, `not_yet_valid`, `names_missing`
    (`message` lists the names it does not cover), `chain_incomplete`, `not_served_here` (the site is
    not served from our servers), or `preview_only` (the site answers only on its free preview address,
    which our own certificate already covers; add a domain first). Needs `sites.panel_access`. Audit-
    logged (never the key).

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteCertificateUpload): P4-021. The customer's own certificate, in PEM. The
            certificate must cover every name the site answers to (its domain, the www/apex partner
            and every alias; not our preview address), be inside its validity window, and match the
            private key. `chain` holds the intermediates; a full chain pasted into `certificate` is
            accepted too (the first block is the site's certificate). ⛔ `private_key` (unencrypted
            PEM) is write-only: it is stored in the secrets vault and nowhere else, never returned or
            logged.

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
    body: SiteCertificateUpload,
) -> Error | SiteCertificateStatus | None:
    """Use your own certificate for this site.

     P4-021, every plan. Validates the certificate (covers every name the site answers to, in date,
    matches the key, chain links), stores the key in the secrets vault, records it as the site's
    certificate and starts the one-site certificate run that installs it on the site's server. The
    previous certificate keeps serving until the new one is installed, so there is no downtime. A
    refusal is 422 with one `details[]` entry, `field: certificate`, whose `code` names what to fix:
    `not_a_certificate`, `not_a_key`, `key_mismatch`, `expired`, `not_yet_valid`, `names_missing`
    (`message` lists the names it does not cover), `chain_incomplete`, `not_served_here` (the site is
    not served from our servers), or `preview_only` (the site answers only on its free preview address,
    which our own certificate already covers; add a domain first). Needs `sites.panel_access`. Audit-
    logged (never the key).

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteCertificateUpload): P4-021. The customer's own certificate, in PEM. The
            certificate must cover every name the site answers to (its domain, the www/apex partner
            and every alias; not our preview address), be inside its validity window, and match the
            private key. `chain` holds the intermediates; a full chain pasted into `certificate` is
            accepted too (the first block is the site's certificate). ⛔ `private_key` (unencrypted
            PEM) is write-only: it is stored in the secrets vault and nowhere else, never returned or
            logged.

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
