from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.compute_server_limits import ComputeServerLimits
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    server_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/compute/servers/{server_id}/limits".format(
            server_id=quote(str(server_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ComputeServerLimits | Error | None:
    if response.status_code == 200:
        response_200 = ComputeServerLimits.from_dict(response.json())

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ComputeServerLimits | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[ComputeServerLimits | Error]:
    """What a server may hold.

     The machine's ceilings — today, how many websites it may host. Read live from the provider, because
    it is the provider's fact about the contract and a cached ceiling is wrong exactly when a plan
    changes.

    ⛔ **The answer can be "unlimited", and a client must be able to say so.** The field is three-state:
    `null` the provider did not say, `-1` unlimited, `>= 0` a count. On the resold range this genuinely
    is unlimited, which is why adding a website to a machine the customer already owns costs nothing — a
    claim the platform previously made in a code comment and could not put on a screen. Requires
    `sites.view`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeServerLimits | Error]
    """

    kwargs = _get_kwargs(
        server_id=server_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> ComputeServerLimits | Error | None:
    """What a server may hold.

     The machine's ceilings — today, how many websites it may host. Read live from the provider, because
    it is the provider's fact about the contract and a cached ceiling is wrong exactly when a plan
    changes.

    ⛔ **The answer can be "unlimited", and a client must be able to say so.** The field is three-state:
    `null` the provider did not say, `-1` unlimited, `>= 0` a count. On the resold range this genuinely
    is unlimited, which is why adding a website to a machine the customer already owns costs nothing — a
    claim the platform previously made in a code comment and could not put on a screen. Requires
    `sites.view`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeServerLimits | Error
    """

    return sync_detailed(
        server_id=server_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[ComputeServerLimits | Error]:
    """What a server may hold.

     The machine's ceilings — today, how many websites it may host. Read live from the provider, because
    it is the provider's fact about the contract and a cached ceiling is wrong exactly when a plan
    changes.

    ⛔ **The answer can be "unlimited", and a client must be able to say so.** The field is three-state:
    `null` the provider did not say, `-1` unlimited, `>= 0` a count. On the resold range this genuinely
    is unlimited, which is why adding a website to a machine the customer already owns costs nothing — a
    claim the platform previously made in a code comment and could not put on a screen. Requires
    `sites.view`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeServerLimits | Error]
    """

    kwargs = _get_kwargs(
        server_id=server_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> ComputeServerLimits | Error | None:
    """What a server may hold.

     The machine's ceilings — today, how many websites it may host. Read live from the provider, because
    it is the provider's fact about the contract and a cached ceiling is wrong exactly when a plan
    changes.

    ⛔ **The answer can be "unlimited", and a client must be able to say so.** The field is three-state:
    `null` the provider did not say, `-1` unlimited, `>= 0` a count. On the resold range this genuinely
    is unlimited, which is why adding a website to a machine the customer already owns costs nothing — a
    claim the platform previously made in a code comment and could not put on a screen. Requires
    `sites.view`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeServerLimits | Error
    """

    return (
        await asyncio_detailed(
            server_id=server_id,
            client=client,
        )
    ).parsed
