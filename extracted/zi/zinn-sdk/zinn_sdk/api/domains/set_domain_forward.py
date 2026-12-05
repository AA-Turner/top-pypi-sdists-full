from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.domain_forward_reading import DomainForwardReading
from ...models.domain_forward_write import DomainForwardWrite
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    domain_id: UUID,
    *,
    body: DomainForwardWrite,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/domains/{domain_id}/forward".format(
            domain_id=quote(str(domain_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> DomainForwardReading | Error | None:
    if response.status_code == 200:
        response_200 = DomainForwardReading.from_dict(response.json())

        return response_200

    if response.status_code == 201:
        response_201 = DomainForwardReading.from_dict(response.json())

        return response_201

    if response.status_code == 400:
        response_400 = Error.from_dict(response.json())

        return response_400

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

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
) -> Response[DomainForwardReading | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: DomainForwardWrite,
) -> Response[DomainForwardReading | Error]:
    """Forward a parked domain to another web address (P4-060).

     Saves the forward and points the domain's apex and `www` at the holder edge (the response's `dns` is
    the holder pass outcome: `written`/`already` when they point there, `live_content` when the zone's
    own records answer there instead). Every visit to the apex or `www`, over http or https with a valid
    certificate, then answers `status_code` with `Location` = `target_url`, plus the visited path and
    query when `preserve_path` is true and the target has no query of its own. A bare host is read as
    `https://`. Refused with a 409 `refusal.domain.forwardSiteAttached` for a domain with a site and
    `refusal.domain.forwardNotOurDns` without a zone of ours; a 422
    `refusal.domain.forwardTargetInvalid` / `refusal.domain.forwardTargetLoop` for a target that is not
    an http(s) URL or is the domain itself. Requires `domains.dns.manage`.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (DomainForwardWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DomainForwardReading | Error]
    """

    kwargs = _get_kwargs(
        domain_id=domain_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: DomainForwardWrite,
) -> DomainForwardReading | Error | None:
    """Forward a parked domain to another web address (P4-060).

     Saves the forward and points the domain's apex and `www` at the holder edge (the response's `dns` is
    the holder pass outcome: `written`/`already` when they point there, `live_content` when the zone's
    own records answer there instead). Every visit to the apex or `www`, over http or https with a valid
    certificate, then answers `status_code` with `Location` = `target_url`, plus the visited path and
    query when `preserve_path` is true and the target has no query of its own. A bare host is read as
    `https://`. Refused with a 409 `refusal.domain.forwardSiteAttached` for a domain with a site and
    `refusal.domain.forwardNotOurDns` without a zone of ours; a 422
    `refusal.domain.forwardTargetInvalid` / `refusal.domain.forwardTargetLoop` for a target that is not
    an http(s) URL or is the domain itself. Requires `domains.dns.manage`.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (DomainForwardWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DomainForwardReading | Error
    """

    return sync_detailed(
        domain_id=domain_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: DomainForwardWrite,
) -> Response[DomainForwardReading | Error]:
    """Forward a parked domain to another web address (P4-060).

     Saves the forward and points the domain's apex and `www` at the holder edge (the response's `dns` is
    the holder pass outcome: `written`/`already` when they point there, `live_content` when the zone's
    own records answer there instead). Every visit to the apex or `www`, over http or https with a valid
    certificate, then answers `status_code` with `Location` = `target_url`, plus the visited path and
    query when `preserve_path` is true and the target has no query of its own. A bare host is read as
    `https://`. Refused with a 409 `refusal.domain.forwardSiteAttached` for a domain with a site and
    `refusal.domain.forwardNotOurDns` without a zone of ours; a 422
    `refusal.domain.forwardTargetInvalid` / `refusal.domain.forwardTargetLoop` for a target that is not
    an http(s) URL or is the domain itself. Requires `domains.dns.manage`.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (DomainForwardWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DomainForwardReading | Error]
    """

    kwargs = _get_kwargs(
        domain_id=domain_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: DomainForwardWrite,
) -> DomainForwardReading | Error | None:
    """Forward a parked domain to another web address (P4-060).

     Saves the forward and points the domain's apex and `www` at the holder edge (the response's `dns` is
    the holder pass outcome: `written`/`already` when they point there, `live_content` when the zone's
    own records answer there instead). Every visit to the apex or `www`, over http or https with a valid
    certificate, then answers `status_code` with `Location` = `target_url`, plus the visited path and
    query when `preserve_path` is true and the target has no query of its own. A bare host is read as
    `https://`. Refused with a 409 `refusal.domain.forwardSiteAttached` for a domain with a site and
    `refusal.domain.forwardNotOurDns` without a zone of ours; a 422
    `refusal.domain.forwardTargetInvalid` / `refusal.domain.forwardTargetLoop` for a target that is not
    an http(s) URL or is the domain itself. Requires `domains.dns.manage`.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (DomainForwardWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DomainForwardReading | Error
    """

    return (
        await asyncio_detailed(
            domain_id=domain_id,
            client=client,
            body=body,
        )
    ).parsed
