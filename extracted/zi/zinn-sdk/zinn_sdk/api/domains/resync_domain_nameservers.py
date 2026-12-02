from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.domain_nameserver_resync import DomainNameserverResync
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    domain_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/domains/{domain_id}/nameservers/resync".format(
            domain_id=quote(str(domain_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> DomainNameserverResync | Error | None:
    if response.status_code == 202:
        response_202 = DomainNameserverResync.from_dict(response.json())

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

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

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
) -> Response[DomainNameserverResync | Error]:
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
) -> Response[DomainNameserverResync | Error]:
    """Point this domain's nameservers at its site — or at our DNS — now.

     Starts a durable resync (a Temporal workflow) that re-derives the nameservers the domain's site
    needs from the DNS provider actually holding its zone, and sets them at the registrar — ours, or the
    customer's connected one. Returns `202`; the outcome lands on `last_outcome` a few seconds later.

    A domain with **no site** (docs/844) is "use our nameservers": when we hold no zone for it
    (`has_zone: false`) the press PREPARES one on our DNS with a copy of what the domain publishes today
    and changes nothing at the registrar (`last_outcome: zone_prepared`), so the records can be checked
    first; when we do, the press delegates the domain to the nameservers that zone reports. `409` when
    no credential we hold can move it (`holder` `none` or `locked`). Requires `domains.dns.manage`.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DomainNameserverResync | Error]
    """

    kwargs = _get_kwargs(
        domain_id=domain_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> DomainNameserverResync | Error | None:
    """Point this domain's nameservers at its site — or at our DNS — now.

     Starts a durable resync (a Temporal workflow) that re-derives the nameservers the domain's site
    needs from the DNS provider actually holding its zone, and sets them at the registrar — ours, or the
    customer's connected one. Returns `202`; the outcome lands on `last_outcome` a few seconds later.

    A domain with **no site** (docs/844) is "use our nameservers": when we hold no zone for it
    (`has_zone: false`) the press PREPARES one on our DNS with a copy of what the domain publishes today
    and changes nothing at the registrar (`last_outcome: zone_prepared`), so the records can be checked
    first; when we do, the press delegates the domain to the nameservers that zone reports. `409` when
    no credential we hold can move it (`holder` `none` or `locked`). Requires `domains.dns.manage`.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DomainNameserverResync | Error
    """

    return sync_detailed(
        domain_id=domain_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[DomainNameserverResync | Error]:
    """Point this domain's nameservers at its site — or at our DNS — now.

     Starts a durable resync (a Temporal workflow) that re-derives the nameservers the domain's site
    needs from the DNS provider actually holding its zone, and sets them at the registrar — ours, or the
    customer's connected one. Returns `202`; the outcome lands on `last_outcome` a few seconds later.

    A domain with **no site** (docs/844) is "use our nameservers": when we hold no zone for it
    (`has_zone: false`) the press PREPARES one on our DNS with a copy of what the domain publishes today
    and changes nothing at the registrar (`last_outcome: zone_prepared`), so the records can be checked
    first; when we do, the press delegates the domain to the nameservers that zone reports. `409` when
    no credential we hold can move it (`holder` `none` or `locked`). Requires `domains.dns.manage`.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DomainNameserverResync | Error]
    """

    kwargs = _get_kwargs(
        domain_id=domain_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> DomainNameserverResync | Error | None:
    """Point this domain's nameservers at its site — or at our DNS — now.

     Starts a durable resync (a Temporal workflow) that re-derives the nameservers the domain's site
    needs from the DNS provider actually holding its zone, and sets them at the registrar — ours, or the
    customer's connected one. Returns `202`; the outcome lands on `last_outcome` a few seconds later.

    A domain with **no site** (docs/844) is "use our nameservers": when we hold no zone for it
    (`has_zone: false`) the press PREPARES one on our DNS with a copy of what the domain publishes today
    and changes nothing at the registrar (`last_outcome: zone_prepared`), so the records can be checked
    first; when we do, the press delegates the domain to the nameservers that zone reports. `409` when
    no credential we hold can move it (`holder` `none` or `locked`). Requires `domains.dns.manage`.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DomainNameserverResync | Error
    """

    return (
        await asyncio_detailed(
            domain_id=domain_id,
            client=client,
        )
    ).parsed
