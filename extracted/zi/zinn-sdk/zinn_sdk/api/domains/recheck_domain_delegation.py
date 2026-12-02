from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.delegation import Delegation
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    domain_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/domains/{domain_id}/delegation".format(
            domain_id=quote(str(domain_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Delegation | Error | None:
    if response.status_code == 200:
        response_200 = Delegation.from_dict(response.json())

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Delegation | Error]:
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
) -> Response[Delegation | Error]:
    """Check the delegation again now, and restart the fast poll.

     Forces a live lookup regardless of how recently one ran, records it, and restarts the **backoff
    ladder** — 30-second checks for the next ten minutes, then 2 minutes, 15 minutes, hourly, giving up
    after 7 days.

    The customer pressing "Check again" tells us the one thing we cannot otherwise know: they have just
    changed their nameservers at the registrar. That is exactly the window in which the answer is about
    to change, so it is the window worth checking aggressively.

    Same body and same status codes as the `GET`. Requires `sites.view`, not `domains.dns.manage`: it
    changes nothing about the domain — it reads the public internet and writes down what it saw — and
    gating it behind a management permission would leave a read-only user watching a page that can never
    refresh.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Delegation | Error]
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
) -> Delegation | Error | None:
    """Check the delegation again now, and restart the fast poll.

     Forces a live lookup regardless of how recently one ran, records it, and restarts the **backoff
    ladder** — 30-second checks for the next ten minutes, then 2 minutes, 15 minutes, hourly, giving up
    after 7 days.

    The customer pressing "Check again" tells us the one thing we cannot otherwise know: they have just
    changed their nameservers at the registrar. That is exactly the window in which the answer is about
    to change, so it is the window worth checking aggressively.

    Same body and same status codes as the `GET`. Requires `sites.view`, not `domains.dns.manage`: it
    changes nothing about the domain — it reads the public internet and writes down what it saw — and
    gating it behind a management permission would leave a read-only user watching a page that can never
    refresh.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Delegation | Error
    """

    return sync_detailed(
        domain_id=domain_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Delegation | Error]:
    """Check the delegation again now, and restart the fast poll.

     Forces a live lookup regardless of how recently one ran, records it, and restarts the **backoff
    ladder** — 30-second checks for the next ten minutes, then 2 minutes, 15 minutes, hourly, giving up
    after 7 days.

    The customer pressing "Check again" tells us the one thing we cannot otherwise know: they have just
    changed their nameservers at the registrar. That is exactly the window in which the answer is about
    to change, so it is the window worth checking aggressively.

    Same body and same status codes as the `GET`. Requires `sites.view`, not `domains.dns.manage`: it
    changes nothing about the domain — it reads the public internet and writes down what it saw — and
    gating it behind a management permission would leave a read-only user watching a page that can never
    refresh.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Delegation | Error]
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
) -> Delegation | Error | None:
    """Check the delegation again now, and restart the fast poll.

     Forces a live lookup regardless of how recently one ran, records it, and restarts the **backoff
    ladder** — 30-second checks for the next ten minutes, then 2 minutes, 15 minutes, hourly, giving up
    after 7 days.

    The customer pressing "Check again" tells us the one thing we cannot otherwise know: they have just
    changed their nameservers at the registrar. That is exactly the window in which the answer is about
    to change, so it is the window worth checking aggressively.

    Same body and same status codes as the `GET`. Requires `sites.view`, not `domains.dns.manage`: it
    changes nothing about the domain — it reads the public internet and writes down what it saw — and
    gating it behind a management permission would leave a read-only user watching a page that can never
    refresh.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Delegation | Error
    """

    return (
        await asyncio_detailed(
            domain_id=domain_id,
            client=client,
        )
    ).parsed
