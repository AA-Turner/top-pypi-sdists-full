from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.reveal_compute_server_administrator_password_response_200 import (
    RevealComputeServerAdministratorPasswordResponse200,
)
from ...types import Response


def _get_kwargs(
    server_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/compute/servers/{server_id}/administrator-password".format(
            server_id=quote(str(server_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | RevealComputeServerAdministratorPasswordResponse200 | None:
    if response.status_code == 200:
        response_200 = RevealComputeServerAdministratorPasswordResponse200.from_dict(response.json())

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
) -> Response[Error | RevealComputeServerAdministratorPasswordResponse200]:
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
) -> Response[Error | RevealComputeServerAdministratorPasswordResponse200]:
    """Show a Windows server's Administrator password.

     A Windows Server machine is reached over Remote Desktop with the Administrator password minted when
    it was built (SSH keys do not apply). We keep that password in our secret store until you delete it,
    and this call shows it. It is a POST so nothing caches or prefetches it, and the response is `Cache-
    Control: no-store`.

    ⛔ Requires `sites.delete`, like the root-password reset: the password is total control of the
    machine. Each read is audit-logged as a fact (who, which machine), never with the value. `422` when
    no password is held: a Linux machine never has one, and a Windows one loses it once deleted. `503`
    when the secret store cannot be read.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RevealComputeServerAdministratorPasswordResponse200]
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
) -> Error | RevealComputeServerAdministratorPasswordResponse200 | None:
    """Show a Windows server's Administrator password.

     A Windows Server machine is reached over Remote Desktop with the Administrator password minted when
    it was built (SSH keys do not apply). We keep that password in our secret store until you delete it,
    and this call shows it. It is a POST so nothing caches or prefetches it, and the response is `Cache-
    Control: no-store`.

    ⛔ Requires `sites.delete`, like the root-password reset: the password is total control of the
    machine. Each read is audit-logged as a fact (who, which machine), never with the value. `422` when
    no password is held: a Linux machine never has one, and a Windows one loses it once deleted. `503`
    when the secret store cannot be read.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RevealComputeServerAdministratorPasswordResponse200
    """

    return sync_detailed(
        server_id=server_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | RevealComputeServerAdministratorPasswordResponse200]:
    """Show a Windows server's Administrator password.

     A Windows Server machine is reached over Remote Desktop with the Administrator password minted when
    it was built (SSH keys do not apply). We keep that password in our secret store until you delete it,
    and this call shows it. It is a POST so nothing caches or prefetches it, and the response is `Cache-
    Control: no-store`.

    ⛔ Requires `sites.delete`, like the root-password reset: the password is total control of the
    machine. Each read is audit-logged as a fact (who, which machine), never with the value. `422` when
    no password is held: a Linux machine never has one, and a Windows one loses it once deleted. `503`
    when the secret store cannot be read.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RevealComputeServerAdministratorPasswordResponse200]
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
) -> Error | RevealComputeServerAdministratorPasswordResponse200 | None:
    """Show a Windows server's Administrator password.

     A Windows Server machine is reached over Remote Desktop with the Administrator password minted when
    it was built (SSH keys do not apply). We keep that password in our secret store until you delete it,
    and this call shows it. It is a POST so nothing caches or prefetches it, and the response is `Cache-
    Control: no-store`.

    ⛔ Requires `sites.delete`, like the root-password reset: the password is total control of the
    machine. Each read is audit-logged as a fact (who, which machine), never with the value. `422` when
    no password is held: a Linux machine never has one, and a Windows one loses it once deleted. `503`
    when the secret store cannot be read.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RevealComputeServerAdministratorPasswordResponse200
    """

    return (
        await asyncio_detailed(
            server_id=server_id,
            client=client,
        )
    ).parsed
