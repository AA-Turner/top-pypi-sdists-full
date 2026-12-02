from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.storage_bucket import StorageBucket
from ...models.storage_bucket_write import StorageBucketWrite
from ...types import Response


def _get_kwargs(
    *,
    body: StorageBucketWrite,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/storage/buckets",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | StorageBucket | None:
    if response.status_code == 201:
        response_201 = StorageBucket.from_dict(response.json())

        return response_201

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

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


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | StorageBucket]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: StorageBucketWrite,
) -> Response[Error | StorageBucket]:
    """Provision Zinn® storage, or attach a bucket of your own.

     With `ownership: zinn` this provisions storage on our own backend and needs nothing else. With
    `ownership: customer` it attaches an existing S3-compatible bucket and requires `bucket_name`,
    `endpoint`, `access_key_id` and `secret_access_key`. A caller in more than one organisation who
    selects none (`X-Zinn-Org` or `?org_id=`) gets `422` and nothing is created.

    The key pair is written to Vault and never to a column; the bucket is created `pending` and only
    becomes `active` once the write has returned, so a failure part way leaves a visibly unfinished
    bucket rather than one that reads as configured and cannot sign. Requires `storage.manage`.

    With `ownership: zinn` the organisation must hold a plan that includes object storage
    (`object_storage_gb` granted — `0` counts). Without one this answers `422` with `code:
    FEATURE_NOT_INCLUDED` and `details[].message: object_storage_gb`, and creates nothing (D26223).
    `ownership: customer` is never refused for this.

    Args:
        body (StorageBucketWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StorageBucket]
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
    body: StorageBucketWrite,
) -> Error | StorageBucket | None:
    """Provision Zinn® storage, or attach a bucket of your own.

     With `ownership: zinn` this provisions storage on our own backend and needs nothing else. With
    `ownership: customer` it attaches an existing S3-compatible bucket and requires `bucket_name`,
    `endpoint`, `access_key_id` and `secret_access_key`. A caller in more than one organisation who
    selects none (`X-Zinn-Org` or `?org_id=`) gets `422` and nothing is created.

    The key pair is written to Vault and never to a column; the bucket is created `pending` and only
    becomes `active` once the write has returned, so a failure part way leaves a visibly unfinished
    bucket rather than one that reads as configured and cannot sign. Requires `storage.manage`.

    With `ownership: zinn` the organisation must hold a plan that includes object storage
    (`object_storage_gb` granted — `0` counts). Without one this answers `422` with `code:
    FEATURE_NOT_INCLUDED` and `details[].message: object_storage_gb`, and creates nothing (D26223).
    `ownership: customer` is never refused for this.

    Args:
        body (StorageBucketWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StorageBucket
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: StorageBucketWrite,
) -> Response[Error | StorageBucket]:
    """Provision Zinn® storage, or attach a bucket of your own.

     With `ownership: zinn` this provisions storage on our own backend and needs nothing else. With
    `ownership: customer` it attaches an existing S3-compatible bucket and requires `bucket_name`,
    `endpoint`, `access_key_id` and `secret_access_key`. A caller in more than one organisation who
    selects none (`X-Zinn-Org` or `?org_id=`) gets `422` and nothing is created.

    The key pair is written to Vault and never to a column; the bucket is created `pending` and only
    becomes `active` once the write has returned, so a failure part way leaves a visibly unfinished
    bucket rather than one that reads as configured and cannot sign. Requires `storage.manage`.

    With `ownership: zinn` the organisation must hold a plan that includes object storage
    (`object_storage_gb` granted — `0` counts). Without one this answers `422` with `code:
    FEATURE_NOT_INCLUDED` and `details[].message: object_storage_gb`, and creates nothing (D26223).
    `ownership: customer` is never refused for this.

    Args:
        body (StorageBucketWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StorageBucket]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: StorageBucketWrite,
) -> Error | StorageBucket | None:
    """Provision Zinn® storage, or attach a bucket of your own.

     With `ownership: zinn` this provisions storage on our own backend and needs nothing else. With
    `ownership: customer` it attaches an existing S3-compatible bucket and requires `bucket_name`,
    `endpoint`, `access_key_id` and `secret_access_key`. A caller in more than one organisation who
    selects none (`X-Zinn-Org` or `?org_id=`) gets `422` and nothing is created.

    The key pair is written to Vault and never to a column; the bucket is created `pending` and only
    becomes `active` once the write has returned, so a failure part way leaves a visibly unfinished
    bucket rather than one that reads as configured and cannot sign. Requires `storage.manage`.

    With `ownership: zinn` the organisation must hold a plan that includes object storage
    (`object_storage_gb` granted — `0` counts). Without one this answers `422` with `code:
    FEATURE_NOT_INCLUDED` and `details[].message: object_storage_gb`, and creates nothing (D26223).
    `ownership: customer` is never refused for this.

    Args:
        body (StorageBucketWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StorageBucket
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
