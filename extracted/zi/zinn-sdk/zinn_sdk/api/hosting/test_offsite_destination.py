from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.offsite_destination import OffsiteDestination
from ...types import Response


def _get_kwargs(
    destination_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/offsite-destinations/{destination_id}/test".format(
            destination_id=quote(str(destination_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | OffsiteDestination | None:
    if response.status_code == 200:
        response_200 = OffsiteDestination.from_dict(response.json())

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
    destination_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | OffsiteDestination]:
    """Prove the round trip again and record the answer.

     Writes, reads back and deletes a test file. Always `200`; the verdict is in `status` and
    `last_check_code`. Requires `hosting.backup.manage`.

    Args:
        destination_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | OffsiteDestination]
    """

    kwargs = _get_kwargs(
        destination_id=destination_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    destination_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | OffsiteDestination | None:
    """Prove the round trip again and record the answer.

     Writes, reads back and deletes a test file. Always `200`; the verdict is in `status` and
    `last_check_code`. Requires `hosting.backup.manage`.

    Args:
        destination_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | OffsiteDestination
    """

    return sync_detailed(
        destination_id=destination_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    destination_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | OffsiteDestination]:
    """Prove the round trip again and record the answer.

     Writes, reads back and deletes a test file. Always `200`; the verdict is in `status` and
    `last_check_code`. Requires `hosting.backup.manage`.

    Args:
        destination_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | OffsiteDestination]
    """

    kwargs = _get_kwargs(
        destination_id=destination_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    destination_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | OffsiteDestination | None:
    """Prove the round trip again and record the answer.

     Writes, reads back and deletes a test file. Always `200`; the verdict is in `status` and
    `last_check_code`. Requires `hosting.backup.manage`.

    Args:
        destination_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | OffsiteDestination
    """

    return (
        await asyncio_detailed(
            destination_id=destination_id,
            client=client,
        )
    ).parsed
