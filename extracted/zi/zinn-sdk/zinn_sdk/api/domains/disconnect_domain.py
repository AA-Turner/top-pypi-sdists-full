from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    domain_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "delete",
        "url": "/v1/domains/{domain_id}/disconnect".format(
            domain_id=quote(str(domain_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Any | Error | None:
    if response.status_code == 204:
        response_204 = cast(Any, None)
        return response_204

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Any | Error]:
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
) -> Response[Any | Error]:
    """Stop hosting a connected domain's DNS, and delete its zone.

     The other half of `connectDomain`, and not optional: a create with no delete is how an estate fills
    with dead zones — config nobody serves, still counting against a provider's zone cap and
    indistinguishable from live config later.

    Removes the zone at the DNS provider, releases the provider-account placement so the pool stops
    counting it, then deletes the row and emits `domain.disconnected`. ⛔ **Not `domain.deleted`**
    (W42-R): that event renders to the customer as a registry release — *"it is no longer yours, anyone
    may now register it"* — which is a statement about a registration **we held**. Stopping DNS hosting
    for a name somebody else registered is a statement about our service, and the two were one event
    until 2026-09-09. **The zone goes first**: if the provider call fails this is a `503` and nothing is
    changed, because deleting the row first would strand the zone with nothing left pointing at it. A
    zone already absent at the provider is a success, not an error — otherwise a row could exist that
    nobody can ever remove.

    ⛔ Only a **connected** domain. One registered with us is held at a registrar with a renewal cycle
    attached, so removing it here would orphan the registration rather than end it — that is the
    transfer-out/expiry lifecycle. Attempting it is a `409`. Requires `domains.dns.manage`.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error]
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
) -> Any | Error | None:
    """Stop hosting a connected domain's DNS, and delete its zone.

     The other half of `connectDomain`, and not optional: a create with no delete is how an estate fills
    with dead zones — config nobody serves, still counting against a provider's zone cap and
    indistinguishable from live config later.

    Removes the zone at the DNS provider, releases the provider-account placement so the pool stops
    counting it, then deletes the row and emits `domain.disconnected`. ⛔ **Not `domain.deleted`**
    (W42-R): that event renders to the customer as a registry release — *"it is no longer yours, anyone
    may now register it"* — which is a statement about a registration **we held**. Stopping DNS hosting
    for a name somebody else registered is a statement about our service, and the two were one event
    until 2026-09-09. **The zone goes first**: if the provider call fails this is a `503` and nothing is
    changed, because deleting the row first would strand the zone with nothing left pointing at it. A
    zone already absent at the provider is a success, not an error — otherwise a row could exist that
    nobody can ever remove.

    ⛔ Only a **connected** domain. One registered with us is held at a registrar with a renewal cycle
    attached, so removing it here would orphan the registration rather than end it — that is the
    transfer-out/expiry lifecycle. Attempting it is a `409`. Requires `domains.dns.manage`.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error
    """

    return sync_detailed(
        domain_id=domain_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Any | Error]:
    """Stop hosting a connected domain's DNS, and delete its zone.

     The other half of `connectDomain`, and not optional: a create with no delete is how an estate fills
    with dead zones — config nobody serves, still counting against a provider's zone cap and
    indistinguishable from live config later.

    Removes the zone at the DNS provider, releases the provider-account placement so the pool stops
    counting it, then deletes the row and emits `domain.disconnected`. ⛔ **Not `domain.deleted`**
    (W42-R): that event renders to the customer as a registry release — *"it is no longer yours, anyone
    may now register it"* — which is a statement about a registration **we held**. Stopping DNS hosting
    for a name somebody else registered is a statement about our service, and the two were one event
    until 2026-09-09. **The zone goes first**: if the provider call fails this is a `503` and nothing is
    changed, because deleting the row first would strand the zone with nothing left pointing at it. A
    zone already absent at the provider is a success, not an error — otherwise a row could exist that
    nobody can ever remove.

    ⛔ Only a **connected** domain. One registered with us is held at a registrar with a renewal cycle
    attached, so removing it here would orphan the registration rather than end it — that is the
    transfer-out/expiry lifecycle. Attempting it is a `409`. Requires `domains.dns.manage`.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error]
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
) -> Any | Error | None:
    """Stop hosting a connected domain's DNS, and delete its zone.

     The other half of `connectDomain`, and not optional: a create with no delete is how an estate fills
    with dead zones — config nobody serves, still counting against a provider's zone cap and
    indistinguishable from live config later.

    Removes the zone at the DNS provider, releases the provider-account placement so the pool stops
    counting it, then deletes the row and emits `domain.disconnected`. ⛔ **Not `domain.deleted`**
    (W42-R): that event renders to the customer as a registry release — *"it is no longer yours, anyone
    may now register it"* — which is a statement about a registration **we held**. Stopping DNS hosting
    for a name somebody else registered is a statement about our service, and the two were one event
    until 2026-09-09. **The zone goes first**: if the provider call fails this is a `503` and nothing is
    changed, because deleting the row first would strand the zone with nothing left pointing at it. A
    zone already absent at the provider is a success, not an error — otherwise a row could exist that
    nobody can ever remove.

    ⛔ Only a **connected** domain. One registered with us is held at a registrar with a renewal cycle
    attached, so removing it here would orphan the registration rather than end it — that is the
    transfer-out/expiry lifecycle. Attempting it is a `409`. Requires `domains.dns.manage`.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error
    """

    return (
        await asyncio_detailed(
            domain_id=domain_id,
            client=client,
        )
    ).parsed
