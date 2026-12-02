from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.restore_quote import RestoreQuote
from ...types import Response


def _get_kwargs(
    domain_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/domains/{domain_id}/restore-quote".format(
            domain_id=quote(str(domain_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | RestoreQuote | None:
    if response.status_code == 200:
        response_200 = RestoreQuote.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | RestoreQuote]:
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
) -> Response[Error | RestoreQuote]:
    """What it costs to restore a lapsed domain.

     The registry redemption fee for a domain that has fallen into `redemption`, and whether it can be
    restored at all. Priced in the caller's display currency (`X-Zinn-Currency`, falling back to USD)
    from the TLD catalogue.

    A domain that has not lapsed that far needs a **renewal**, not a restore, and is answered
    `restorable: false` rather than quoted — a redemption fee is many times a renewal, so quoting one in
    the wrong state would overcharge for a renewal. Requires `sites.view`.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RestoreQuote]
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
) -> Error | RestoreQuote | None:
    """What it costs to restore a lapsed domain.

     The registry redemption fee for a domain that has fallen into `redemption`, and whether it can be
    restored at all. Priced in the caller's display currency (`X-Zinn-Currency`, falling back to USD)
    from the TLD catalogue.

    A domain that has not lapsed that far needs a **renewal**, not a restore, and is answered
    `restorable: false` rather than quoted — a redemption fee is many times a renewal, so quoting one in
    the wrong state would overcharge for a renewal. Requires `sites.view`.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RestoreQuote
    """

    return sync_detailed(
        domain_id=domain_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | RestoreQuote]:
    """What it costs to restore a lapsed domain.

     The registry redemption fee for a domain that has fallen into `redemption`, and whether it can be
    restored at all. Priced in the caller's display currency (`X-Zinn-Currency`, falling back to USD)
    from the TLD catalogue.

    A domain that has not lapsed that far needs a **renewal**, not a restore, and is answered
    `restorable: false` rather than quoted — a redemption fee is many times a renewal, so quoting one in
    the wrong state would overcharge for a renewal. Requires `sites.view`.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RestoreQuote]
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
) -> Error | RestoreQuote | None:
    """What it costs to restore a lapsed domain.

     The registry redemption fee for a domain that has fallen into `redemption`, and whether it can be
    restored at all. Priced in the caller's display currency (`X-Zinn-Currency`, falling back to USD)
    from the TLD catalogue.

    A domain that has not lapsed that far needs a **renewal**, not a restore, and is answered
    `restorable: false` rather than quoted — a redemption fee is many times a renewal, so quoting one in
    the wrong state would overcharge for a renewal. Requires `sites.view`.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RestoreQuote
    """

    return (
        await asyncio_detailed(
            domain_id=domain_id,
            client=client,
        )
    ).parsed
