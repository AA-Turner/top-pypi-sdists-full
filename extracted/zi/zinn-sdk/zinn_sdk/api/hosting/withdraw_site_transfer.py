from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_transfer import SiteTransfer
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "delete",
        "url": "/v1/sites/{site_id}/transfer".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SiteTransfer | None:
    if response.status_code == 200:
        response_200 = SiteTransfer.from_dict(response.json())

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

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SiteTransfer]:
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
) -> Response[Error | SiteTransfer]:
    """Withdraw this site's pending transfer offer.

     The sender takes the offer back. Takes no body and returns the offer, which will read `cancelled`.

    ⛔ **`DELETE` on the *offer*, not `POST …/cancel`** — the resource being removed is the pending
    offer, and giving the undo its own noun means no request body can turn a withdrawal into something
    else by being slightly wrong.

    `404` when there is no pending offer. Requires `sites.view` **and** `sites.transfer`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteTransfer]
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
) -> Error | SiteTransfer | None:
    """Withdraw this site's pending transfer offer.

     The sender takes the offer back. Takes no body and returns the offer, which will read `cancelled`.

    ⛔ **`DELETE` on the *offer*, not `POST …/cancel`** — the resource being removed is the pending
    offer, and giving the undo its own noun means no request body can turn a withdrawal into something
    else by being slightly wrong.

    `404` when there is no pending offer. Requires `sites.view` **and** `sites.transfer`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteTransfer
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteTransfer]:
    """Withdraw this site's pending transfer offer.

     The sender takes the offer back. Takes no body and returns the offer, which will read `cancelled`.

    ⛔ **`DELETE` on the *offer*, not `POST …/cancel`** — the resource being removed is the pending
    offer, and giving the undo its own noun means no request body can turn a withdrawal into something
    else by being slightly wrong.

    `404` when there is no pending offer. Requires `sites.view` **and** `sites.transfer`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteTransfer]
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
) -> Error | SiteTransfer | None:
    """Withdraw this site's pending transfer offer.

     The sender takes the offer back. Takes no body and returns the offer, which will read `cancelled`.

    ⛔ **`DELETE` on the *offer*, not `POST …/cancel`** — the resource being removed is the pending
    offer, and giving the undo its own noun means no request body can turn a withdrawal into something
    else by being slightly wrong.

    `404` when there is no pending offer. Requires `sites.view` **and** `sites.transfer`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteTransfer
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
