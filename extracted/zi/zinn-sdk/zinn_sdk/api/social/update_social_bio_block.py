from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.social_bio_block import SocialBioBlock
from ...models.social_bio_block_write import SocialBioBlockWrite
from ...types import Response


def _get_kwargs(
    block_id: UUID,
    *,
    body: SocialBioBlockWrite,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/social/bio-page/blocks/{block_id}".format(
            block_id=quote(str(block_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SocialBioBlock | None:
    if response.status_code == 200:
        response_200 = SocialBioBlock.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SocialBioBlock]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    block_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SocialBioBlockWrite,
) -> Response[Error | SocialBioBlock]:
    """Change a block's label, address, data or whether it shows.

    Args:
        block_id (UUID):
        body (SocialBioBlockWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SocialBioBlock]
    """

    kwargs = _get_kwargs(
        block_id=block_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    block_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SocialBioBlockWrite,
) -> Error | SocialBioBlock | None:
    """Change a block's label, address, data or whether it shows.

    Args:
        block_id (UUID):
        body (SocialBioBlockWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SocialBioBlock
    """

    return sync_detailed(
        block_id=block_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    block_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SocialBioBlockWrite,
) -> Response[Error | SocialBioBlock]:
    """Change a block's label, address, data or whether it shows.

    Args:
        block_id (UUID):
        body (SocialBioBlockWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SocialBioBlock]
    """

    kwargs = _get_kwargs(
        block_id=block_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    block_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SocialBioBlockWrite,
) -> Error | SocialBioBlock | None:
    """Change a block's label, address, data or whether it shows.

    Args:
        block_id (UUID):
        body (SocialBioBlockWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SocialBioBlock
    """

    return (
        await asyncio_detailed(
            block_id=block_id,
            client=client,
            body=body,
        )
    ).parsed
