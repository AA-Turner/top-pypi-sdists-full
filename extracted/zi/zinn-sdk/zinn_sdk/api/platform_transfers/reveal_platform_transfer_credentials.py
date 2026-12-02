from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.platform_transfer_credentials import PlatformTransferCredentials
from ...models.reveal_platform_transfer_credentials_side import RevealPlatformTransferCredentialsSide
from ...types import Response


def _get_kwargs(
    transfer_id: UUID,
    side: RevealPlatformTransferCredentialsSide,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/platform-transfers/{transfer_id}/credentials/{side}".format(
            transfer_id=quote(str(transfer_id), safe=""),
            side=quote(str(side), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PlatformTransferCredentials | None:
    if response.status_code == 200:
        response_200 = PlatformTransferCredentials.from_dict(response.json())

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
) -> Response[Error | PlatformTransferCredentials]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    transfer_id: UUID,
    side: RevealPlatformTransferCredentialsSide,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | PlatformTransferCredentials]:
    """Read one store login for a transfer (staff, audited).

     Reads the login for the old (`source`) or new (`target`) store from the secrets vault at request
    time. POST so it is never prefetched or cached; every read is audit-logged with who read which side.
    `404` when no login is stored (never given, or deleted after the job). Requires `extras.fulfil`.

    Args:
        transfer_id (UUID):
        side (RevealPlatformTransferCredentialsSide):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PlatformTransferCredentials]
    """

    kwargs = _get_kwargs(
        transfer_id=transfer_id,
        side=side,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    transfer_id: UUID,
    side: RevealPlatformTransferCredentialsSide,
    *,
    client: AuthenticatedClient | Client,
) -> Error | PlatformTransferCredentials | None:
    """Read one store login for a transfer (staff, audited).

     Reads the login for the old (`source`) or new (`target`) store from the secrets vault at request
    time. POST so it is never prefetched or cached; every read is audit-logged with who read which side.
    `404` when no login is stored (never given, or deleted after the job). Requires `extras.fulfil`.

    Args:
        transfer_id (UUID):
        side (RevealPlatformTransferCredentialsSide):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PlatformTransferCredentials
    """

    return sync_detailed(
        transfer_id=transfer_id,
        side=side,
        client=client,
    ).parsed


async def asyncio_detailed(
    transfer_id: UUID,
    side: RevealPlatformTransferCredentialsSide,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | PlatformTransferCredentials]:
    """Read one store login for a transfer (staff, audited).

     Reads the login for the old (`source`) or new (`target`) store from the secrets vault at request
    time. POST so it is never prefetched or cached; every read is audit-logged with who read which side.
    `404` when no login is stored (never given, or deleted after the job). Requires `extras.fulfil`.

    Args:
        transfer_id (UUID):
        side (RevealPlatformTransferCredentialsSide):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PlatformTransferCredentials]
    """

    kwargs = _get_kwargs(
        transfer_id=transfer_id,
        side=side,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    transfer_id: UUID,
    side: RevealPlatformTransferCredentialsSide,
    *,
    client: AuthenticatedClient | Client,
) -> Error | PlatformTransferCredentials | None:
    """Read one store login for a transfer (staff, audited).

     Reads the login for the old (`source`) or new (`target`) store from the secrets vault at request
    time. POST so it is never prefetched or cached; every read is audit-logged with who read which side.
    `404` when no login is stored (never given, or deleted after the job). Requires `extras.fulfil`.

    Args:
        transfer_id (UUID):
        side (RevealPlatformTransferCredentialsSide):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PlatformTransferCredentials
    """

    return (
        await asyncio_detailed(
            transfer_id=transfer_id,
            side=side,
            client=client,
        )
    ).parsed
