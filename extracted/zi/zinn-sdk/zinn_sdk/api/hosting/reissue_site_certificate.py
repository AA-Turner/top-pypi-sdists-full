from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.reissue_site_certificate_response_202 import ReissueSiteCertificateResponse202
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/certificate/reissue".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ReissueSiteCertificateResponse202 | None:
    if response.status_code == 202:
        response_202 = ReissueSiteCertificateResponse202.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ReissueSiteCertificateResponse202]:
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
) -> Response[Error | ReissueSiteCertificateResponse202]:
    """Try again — find or issue a certificate for this site and install it.

     P4-014. Starts the same re-issue workflow staff use: finds a certificate covering the site or orders
    one, and installs it on the site's server. Nothing is revoked. Refused with 422
    (`refusal.sites.certificateNotPointed`) when the site's domain does not point at us, because the
    certificate authority could not validate it; 429 (`refusal.sites.certificateRetryTooSoon`, with
    `Retry-After`) within 10 minutes of the last run closing. A press while a run is going answers
    `started: false` and starts nothing. Needs `sites.panel_access`. Audit-logged.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ReissueSiteCertificateResponse202]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | ReissueSiteCertificateResponse202 | None:
    """Try again — find or issue a certificate for this site and install it.

     P4-014. Starts the same re-issue workflow staff use: finds a certificate covering the site or orders
    one, and installs it on the site's server. Nothing is revoked. Refused with 422
    (`refusal.sites.certificateNotPointed`) when the site's domain does not point at us, because the
    certificate authority could not validate it; 429 (`refusal.sites.certificateRetryTooSoon`, with
    `Retry-After`) within 10 minutes of the last run closing. A press while a run is going answers
    `started: false` and starts nothing. Needs `sites.panel_access`. Audit-logged.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ReissueSiteCertificateResponse202
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ReissueSiteCertificateResponse202]:
    """Try again — find or issue a certificate for this site and install it.

     P4-014. Starts the same re-issue workflow staff use: finds a certificate covering the site or orders
    one, and installs it on the site's server. Nothing is revoked. Refused with 422
    (`refusal.sites.certificateNotPointed`) when the site's domain does not point at us, because the
    certificate authority could not validate it; 429 (`refusal.sites.certificateRetryTooSoon`, with
    `Retry-After`) within 10 minutes of the last run closing. A press while a run is going answers
    `started: false` and starts nothing. Needs `sites.panel_access`. Audit-logged.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ReissueSiteCertificateResponse202]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | ReissueSiteCertificateResponse202 | None:
    """Try again — find or issue a certificate for this site and install it.

     P4-014. Starts the same re-issue workflow staff use: finds a certificate covering the site or orders
    one, and installs it on the site's server. Nothing is revoked. Refused with 422
    (`refusal.sites.certificateNotPointed`) when the site's domain does not point at us, because the
    certificate authority could not validate it; 429 (`refusal.sites.certificateRetryTooSoon`, with
    `Retry-After`) within 10 minutes of the last run closing. A press while a run is going answers
    `started: false` and starts nothing. Needs `sites.panel_access`. Audit-logged.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ReissueSiteCertificateResponse202
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
