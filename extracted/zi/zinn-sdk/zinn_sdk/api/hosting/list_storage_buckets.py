from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_storage_buckets_response_200 import ListStorageBucketsResponse200
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/storage/buckets",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListStorageBucketsResponse200 | None:
    if response.status_code == 200:
        response_200 = ListStorageBucketsResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ListStorageBucketsResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ListStorageBucketsResponse200]:
    """The organisation's object storage buckets.

     Every bucket this organisation has, ours and its own. A `zinn`-owned bucket is storage we operate
    and bill for; a `customer`-owned one is the organisation's own S3-compatible bucket, which costs us
    nothing and is therefore **not** metered against the plan's `object_storage_gb` allowance.

    `has_credential` reports whether a stored key exists. The credential itself and the Vault path it
    lives at are deliberately absent from this payload: a path is not a secret, but it is a map of where
    our secrets live, and this response reaches a browser. Requires `storage.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListStorageBucketsResponse200]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | ListStorageBucketsResponse200 | None:
    """The organisation's object storage buckets.

     Every bucket this organisation has, ours and its own. A `zinn`-owned bucket is storage we operate
    and bill for; a `customer`-owned one is the organisation's own S3-compatible bucket, which costs us
    nothing and is therefore **not** metered against the plan's `object_storage_gb` allowance.

    `has_credential` reports whether a stored key exists. The credential itself and the Vault path it
    lives at are deliberately absent from this payload: a path is not a secret, but it is a map of where
    our secrets live, and this response reaches a browser. Requires `storage.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListStorageBucketsResponse200
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ListStorageBucketsResponse200]:
    """The organisation's object storage buckets.

     Every bucket this organisation has, ours and its own. A `zinn`-owned bucket is storage we operate
    and bill for; a `customer`-owned one is the organisation's own S3-compatible bucket, which costs us
    nothing and is therefore **not** metered against the plan's `object_storage_gb` allowance.

    `has_credential` reports whether a stored key exists. The credential itself and the Vault path it
    lives at are deliberately absent from this payload: a path is not a secret, but it is a map of where
    our secrets live, and this response reaches a browser. Requires `storage.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListStorageBucketsResponse200]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | ListStorageBucketsResponse200 | None:
    """The organisation's object storage buckets.

     Every bucket this organisation has, ours and its own. A `zinn`-owned bucket is storage we operate
    and bill for; a `customer`-owned one is the organisation's own S3-compatible bucket, which costs us
    nothing and is therefore **not** metered against the plan's `object_storage_gb` allowance.

    `has_credential` reports whether a stored key exists. The credential itself and the Vault path it
    lives at are deliberately absent from this payload: a path is not a secret, but it is a map of where
    our secrets live, and this response reaches a browser. Requires `storage.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListStorageBucketsResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
