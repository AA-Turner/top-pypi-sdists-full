from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.create_storage_access_key_body import CreateStorageAccessKeyBody
from ...models.error import Error
from ...models.storage_access_key_issued import StorageAccessKeyIssued
from ...types import Response


def _get_kwargs(
    *,
    body: CreateStorageAccessKeyBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/storage/keys",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | StorageAccessKeyIssued | None:
    if response.status_code == 201:
        response_201 = StorageAccessKeyIssued.from_dict(response.json())

        return response_201

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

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
) -> Response[Error | StorageAccessKeyIssued]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: CreateStorageAccessKeyBody,
) -> Response[Error | StorageAccessKeyIssued]:
    """Create an S3 access key (the secret is shown once).

     The first key provisions a bucket of the organisation's own (never a key to shared storage); every
    key is scoped to that one bucket. The response carries `secret_access_key` exactly once; it is
    stored nowhere. Needs a plan that includes object storage (`422 FEATURE_NOT_INCLUDED` otherwise).
    `409 KEY_CAPACITY_FULL` when our key capacity is full (the team is alerted); `422 KEY_LIMIT` past 20
    keys. Audit `objectstorage.key.created`. Requires `storage.manage`.

    Args:
        body (CreateStorageAccessKeyBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StorageAccessKeyIssued]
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
    body: CreateStorageAccessKeyBody,
) -> Error | StorageAccessKeyIssued | None:
    """Create an S3 access key (the secret is shown once).

     The first key provisions a bucket of the organisation's own (never a key to shared storage); every
    key is scoped to that one bucket. The response carries `secret_access_key` exactly once; it is
    stored nowhere. Needs a plan that includes object storage (`422 FEATURE_NOT_INCLUDED` otherwise).
    `409 KEY_CAPACITY_FULL` when our key capacity is full (the team is alerted); `422 KEY_LIMIT` past 20
    keys. Audit `objectstorage.key.created`. Requires `storage.manage`.

    Args:
        body (CreateStorageAccessKeyBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StorageAccessKeyIssued
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: CreateStorageAccessKeyBody,
) -> Response[Error | StorageAccessKeyIssued]:
    """Create an S3 access key (the secret is shown once).

     The first key provisions a bucket of the organisation's own (never a key to shared storage); every
    key is scoped to that one bucket. The response carries `secret_access_key` exactly once; it is
    stored nowhere. Needs a plan that includes object storage (`422 FEATURE_NOT_INCLUDED` otherwise).
    `409 KEY_CAPACITY_FULL` when our key capacity is full (the team is alerted); `422 KEY_LIMIT` past 20
    keys. Audit `objectstorage.key.created`. Requires `storage.manage`.

    Args:
        body (CreateStorageAccessKeyBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StorageAccessKeyIssued]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: CreateStorageAccessKeyBody,
) -> Error | StorageAccessKeyIssued | None:
    """Create an S3 access key (the secret is shown once).

     The first key provisions a bucket of the organisation's own (never a key to shared storage); every
    key is scoped to that one bucket. The response carries `secret_access_key` exactly once; it is
    stored nowhere. Needs a plan that includes object storage (`422 FEATURE_NOT_INCLUDED` otherwise).
    `409 KEY_CAPACITY_FULL` when our key capacity is full (the team is alerted); `422 KEY_LIMIT` past 20
    keys. Audit `objectstorage.key.created`. Requires `storage.manage`.

    Args:
        body (CreateStorageAccessKeyBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StorageAccessKeyIssued
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
