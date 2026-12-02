from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.platform_domain import PlatformDomain
from ...models.update_platform_domain_request import UpdatePlatformDomainRequest
from ...types import Response


def _get_kwargs(
    domain_id: UUID,
    *,
    body: UpdatePlatformDomainRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/admin/platform-domains/{domain_id}".format(
            domain_id=quote(str(domain_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | PlatformDomain | None:
    if response.status_code == 200:
        response_200 = PlatformDomain.from_dict(response.json())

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
) -> Response[Error | PlatformDomain]:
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
    body: UpdatePlatformDomainRequest,
) -> Response[Error | PlatformDomain]:
    """Mark a platform domain's DNS as managed by an external app, or hand it back (staff).

     Sets `dns_managed_externally` and converges the holder page at once: `true` strips the holder
    records and their mirror claims from the zone (only records whose value is a holder address — the
    external app's own records are never touched) and nothing writes them again; `false` restores the
    holder page on a domain with no site. Requires `platform.domains.register`. Audit-logged.
    Idempotent.

    Args:
        domain_id (UUID):
        body (UpdatePlatformDomainRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PlatformDomain]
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
    body: UpdatePlatformDomainRequest,
) -> Error | PlatformDomain | None:
    """Mark a platform domain's DNS as managed by an external app, or hand it back (staff).

     Sets `dns_managed_externally` and converges the holder page at once: `true` strips the holder
    records and their mirror claims from the zone (only records whose value is a holder address — the
    external app's own records are never touched) and nothing writes them again; `false` restores the
    holder page on a domain with no site. Requires `platform.domains.register`. Audit-logged.
    Idempotent.

    Args:
        domain_id (UUID):
        body (UpdatePlatformDomainRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PlatformDomain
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
    body: UpdatePlatformDomainRequest,
) -> Response[Error | PlatformDomain]:
    """Mark a platform domain's DNS as managed by an external app, or hand it back (staff).

     Sets `dns_managed_externally` and converges the holder page at once: `true` strips the holder
    records and their mirror claims from the zone (only records whose value is a holder address — the
    external app's own records are never touched) and nothing writes them again; `false` restores the
    holder page on a domain with no site. Requires `platform.domains.register`. Audit-logged.
    Idempotent.

    Args:
        domain_id (UUID):
        body (UpdatePlatformDomainRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PlatformDomain]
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
    body: UpdatePlatformDomainRequest,
) -> Error | PlatformDomain | None:
    """Mark a platform domain's DNS as managed by an external app, or hand it back (staff).

     Sets `dns_managed_externally` and converges the holder page at once: `true` strips the holder
    records and their mirror claims from the zone (only records whose value is a holder address — the
    external app's own records are never touched) and nothing writes them again; `false` restores the
    holder page on a domain with no site. Requires `platform.domains.register`. Audit-logged.
    Idempotent.

    Args:
        domain_id (UUID):
        body (UpdatePlatformDomainRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PlatformDomain
    """

    return (
        await asyncio_detailed(
            domain_id=domain_id,
            client=client,
            body=body,
        )
    ).parsed
