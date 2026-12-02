from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.offsite_destination import OffsiteDestination
from ...models.offsite_destination_write import OffsiteDestinationWrite
from ...types import Response


def _get_kwargs(
    *,
    body: OffsiteDestinationWrite,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/offsite-destinations",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | OffsiteDestination | None:
    if response.status_code == 201:
        response_201 = OffsiteDestination.from_dict(response.json())

        return response_201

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | OffsiteDestination]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: OffsiteDestinationWrite,
) -> Response[Error | OffsiteDestination]:
    """Add a place to send backups to, after proving we can write, read and delete there.

     The destination is saved only after a real round trip: a small test file is written, read back byte
    for byte and deleted. For SFTP the server's host key is read without authenticating and pinned;
    every later connection must present it. Addresses must be on the public internet and S3 endpoints
    must be `https://`. Credentials are write-only and go straight to our secret store with a fresh
    encryption key; every archive is encrypted (AES-256-CTR with HMAC-SHA256) before it leaves us.
    Refusals are `422` with a machine code in `details[0].code`. Requires `hosting.backup.manage`.

    Args:
        body (OffsiteDestinationWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | OffsiteDestination]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: OffsiteDestinationWrite,
) -> Error | OffsiteDestination | None:
    """Add a place to send backups to, after proving we can write, read and delete there.

     The destination is saved only after a real round trip: a small test file is written, read back byte
    for byte and deleted. For SFTP the server's host key is read without authenticating and pinned;
    every later connection must present it. Addresses must be on the public internet and S3 endpoints
    must be `https://`. Credentials are write-only and go straight to our secret store with a fresh
    encryption key; every archive is encrypted (AES-256-CTR with HMAC-SHA256) before it leaves us.
    Refusals are `422` with a machine code in `details[0].code`. Requires `hosting.backup.manage`.

    Args:
        body (OffsiteDestinationWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | OffsiteDestination
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: OffsiteDestinationWrite,
) -> Response[Error | OffsiteDestination]:
    """Add a place to send backups to, after proving we can write, read and delete there.

     The destination is saved only after a real round trip: a small test file is written, read back byte
    for byte and deleted. For SFTP the server's host key is read without authenticating and pinned;
    every later connection must present it. Addresses must be on the public internet and S3 endpoints
    must be `https://`. Credentials are write-only and go straight to our secret store with a fresh
    encryption key; every archive is encrypted (AES-256-CTR with HMAC-SHA256) before it leaves us.
    Refusals are `422` with a machine code in `details[0].code`. Requires `hosting.backup.manage`.

    Args:
        body (OffsiteDestinationWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | OffsiteDestination]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: OffsiteDestinationWrite,
) -> Error | OffsiteDestination | None:
    """Add a place to send backups to, after proving we can write, read and delete there.

     The destination is saved only after a real round trip: a small test file is written, read back byte
    for byte and deleted. For SFTP the server's host key is read without authenticating and pinned;
    every later connection must present it. Addresses must be on the public internet and S3 endpoints
    must be `https://`. Credentials are write-only and go straight to our secret store with a fresh
    encryption key; every archive is encrypted (AES-256-CTR with HMAC-SHA256) before it leaves us.
    Refusals are `422` with a machine code in `details[0].code`. Requires `hosting.backup.manage`.

    Args:
        body (OffsiteDestinationWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | OffsiteDestination
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
