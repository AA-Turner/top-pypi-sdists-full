from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    bucket_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "delete",
        "url": "/v1/storage/buckets/{bucket_id}".format(
            bucket_id=quote(str(bucket_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Any | Error | None:
    if response.status_code == 204:
        response_204 = cast(Any, None)
        return response_204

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Any | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    bucket_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Any | Error]:
    """Forget a bucket.

     Removes the bucket record and, for a bucket of your own, deletes its stored credential.

    A bucket still serving media for one or more sites answers `422` and names them: deleting it would
    leave every rewritten image URL in those sites' published posts pointing at a bucket the platform no
    longer knows about, and the person pressing delete on a storage screen has no way to know that. Turn
    media offload off on those sites first. Requires `storage.manage`.

    Args:
        bucket_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error]
    """

    kwargs = _get_kwargs(
        bucket_id=bucket_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    bucket_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Any | Error | None:
    """Forget a bucket.

     Removes the bucket record and, for a bucket of your own, deletes its stored credential.

    A bucket still serving media for one or more sites answers `422` and names them: deleting it would
    leave every rewritten image URL in those sites' published posts pointing at a bucket the platform no
    longer knows about, and the person pressing delete on a storage screen has no way to know that. Turn
    media offload off on those sites first. Requires `storage.manage`.

    Args:
        bucket_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error
    """

    return sync_detailed(
        bucket_id=bucket_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    bucket_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Any | Error]:
    """Forget a bucket.

     Removes the bucket record and, for a bucket of your own, deletes its stored credential.

    A bucket still serving media for one or more sites answers `422` and names them: deleting it would
    leave every rewritten image URL in those sites' published posts pointing at a bucket the platform no
    longer knows about, and the person pressing delete on a storage screen has no way to know that. Turn
    media offload off on those sites first. Requires `storage.manage`.

    Args:
        bucket_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error]
    """

    kwargs = _get_kwargs(
        bucket_id=bucket_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    bucket_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Any | Error | None:
    """Forget a bucket.

     Removes the bucket record and, for a bucket of your own, deletes its stored credential.

    A bucket still serving media for one or more sites answers `422` and names them: deleting it would
    leave every rewritten image URL in those sites' published posts pointing at a bucket the platform no
    longer knows about, and the person pressing delete on a storage screen has no way to know that. Turn
    media offload off on those sites first. Requires `storage.manage`.

    Args:
        bucket_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error
    """

    return (
        await asyncio_detailed(
            bucket_id=bucket_id,
            client=client,
        )
    ).parsed
