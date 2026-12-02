from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.set_compute_server_rescue_body import SetComputeServerRescueBody
from ...models.set_compute_server_rescue_response_200 import SetComputeServerRescueResponse200
from ...types import Response


def _get_kwargs(
    server_id: UUID,
    *,
    body: SetComputeServerRescueBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/compute/servers/{server_id}/rescue".format(
            server_id=quote(str(server_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SetComputeServerRescueResponse200 | None:
    if response.status_code == 200:
        response_200 = SetComputeServerRescueResponse200.from_dict(response.json())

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
) -> Response[Error | SetComputeServerRescueResponse200]:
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
    body: SetComputeServerRescueBody,
) -> Response[Error | SetComputeServerRescueResponse200]:
    """Turn rescue mode on or off. ⛔ Restarts the machine.

     On: the machine restarts into a rescue system that can read and change everything on its disk, with
    the machine's SSH keys installed. Requires `sites.delete` and the server's name typed in `confirm`
    (checked server-side). The rescue system's root password is in the response once; it is never
    logged, audited or stored. Off: requires `sites.restart`; the machine restarts from its own disk.
    `restarted` is `false` when the machine could not be restarted (for example a billing hold) — start
    it yourself.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SetComputeServerRescueBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SetComputeServerRescueResponse200]
    """

    kwargs = _get_kwargs(
        server_id=server_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SetComputeServerRescueBody,
) -> Error | SetComputeServerRescueResponse200 | None:
    """Turn rescue mode on or off. ⛔ Restarts the machine.

     On: the machine restarts into a rescue system that can read and change everything on its disk, with
    the machine's SSH keys installed. Requires `sites.delete` and the server's name typed in `confirm`
    (checked server-side). The rescue system's root password is in the response once; it is never
    logged, audited or stored. Off: requires `sites.restart`; the machine restarts from its own disk.
    `restarted` is `false` when the machine could not be restarted (for example a billing hold) — start
    it yourself.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SetComputeServerRescueBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SetComputeServerRescueResponse200
    """

    return sync_detailed(
        server_id=server_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SetComputeServerRescueBody,
) -> Response[Error | SetComputeServerRescueResponse200]:
    """Turn rescue mode on or off. ⛔ Restarts the machine.

     On: the machine restarts into a rescue system that can read and change everything on its disk, with
    the machine's SSH keys installed. Requires `sites.delete` and the server's name typed in `confirm`
    (checked server-side). The rescue system's root password is in the response once; it is never
    logged, audited or stored. Off: requires `sites.restart`; the machine restarts from its own disk.
    `restarted` is `false` when the machine could not be restarted (for example a billing hold) — start
    it yourself.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SetComputeServerRescueBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SetComputeServerRescueResponse200]
    """

    kwargs = _get_kwargs(
        server_id=server_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SetComputeServerRescueBody,
) -> Error | SetComputeServerRescueResponse200 | None:
    """Turn rescue mode on or off. ⛔ Restarts the machine.

     On: the machine restarts into a rescue system that can read and change everything on its disk, with
    the machine's SSH keys installed. Requires `sites.delete` and the server's name typed in `confirm`
    (checked server-side). The rescue system's root password is in the response once; it is never
    logged, audited or stored. Off: requires `sites.restart`; the machine restarts from its own disk.
    `restarted` is `false` when the machine could not be restarted (for example a billing hold) — start
    it yourself.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SetComputeServerRescueBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SetComputeServerRescueResponse200
    """

    return (
        await asyncio_detailed(
            server_id=server_id,
            client=client,
            body=body,
        )
    ).parsed
