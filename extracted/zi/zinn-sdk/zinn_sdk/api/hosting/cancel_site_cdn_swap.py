from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.cdn_swap import CdnSwap
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "delete",
        "url": "/v1/sites/{site_id}/cdn/swap".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> CdnSwap | Error | None:
    if response.status_code == 200:
        response_200 = CdnSwap.from_dict(response.json())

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[CdnSwap | Error]:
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
) -> Response[CdnSwap | Error]:
    """Abandon a CDN move and put the site back.

     Rolls a move back and returns the site to the account it came from.

    ⭐ Exists because a move can wait on your registrar indefinitely, and that is the correct state
    rather than a failure — both edges serve the site throughout. Nothing rolls it back on a timer,
    because doing so would move a site that has been served happily from the destination for days.
    **You** say when.

    ⛔ Refused once the move has completed: the source zone has gone by then, so there is nothing to put
    the site back onto. ⛔ Also refused once the domain's nameservers have been changed or the new
    delegation has been seen (`cancellable` is false): the registry already points at the new zone, and
    undoing the move would take the site offline. Requires `hosting.cdn.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CdnSwap | Error]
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
) -> CdnSwap | Error | None:
    """Abandon a CDN move and put the site back.

     Rolls a move back and returns the site to the account it came from.

    ⭐ Exists because a move can wait on your registrar indefinitely, and that is the correct state
    rather than a failure — both edges serve the site throughout. Nothing rolls it back on a timer,
    because doing so would move a site that has been served happily from the destination for days.
    **You** say when.

    ⛔ Refused once the move has completed: the source zone has gone by then, so there is nothing to put
    the site back onto. ⛔ Also refused once the domain's nameservers have been changed or the new
    delegation has been seen (`cancellable` is false): the registry already points at the new zone, and
    undoing the move would take the site offline. Requires `hosting.cdn.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CdnSwap | Error
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[CdnSwap | Error]:
    """Abandon a CDN move and put the site back.

     Rolls a move back and returns the site to the account it came from.

    ⭐ Exists because a move can wait on your registrar indefinitely, and that is the correct state
    rather than a failure — both edges serve the site throughout. Nothing rolls it back on a timer,
    because doing so would move a site that has been served happily from the destination for days.
    **You** say when.

    ⛔ Refused once the move has completed: the source zone has gone by then, so there is nothing to put
    the site back onto. ⛔ Also refused once the domain's nameservers have been changed or the new
    delegation has been seen (`cancellable` is false): the registry already points at the new zone, and
    undoing the move would take the site offline. Requires `hosting.cdn.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CdnSwap | Error]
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
) -> CdnSwap | Error | None:
    """Abandon a CDN move and put the site back.

     Rolls a move back and returns the site to the account it came from.

    ⭐ Exists because a move can wait on your registrar indefinitely, and that is the correct state
    rather than a failure — both edges serve the site throughout. Nothing rolls it back on a timer,
    because doing so would move a site that has been served happily from the destination for days.
    **You** say when.

    ⛔ Refused once the move has completed: the source zone has gone by then, so there is nothing to put
    the site back onto. ⛔ Also refused once the domain's nameservers have been changed or the new
    delegation has been seen (`cancellable` is false): the registry already points at the new zone, and
    undoing the move would take the site offline. Requires `hosting.cdn.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CdnSwap | Error
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
