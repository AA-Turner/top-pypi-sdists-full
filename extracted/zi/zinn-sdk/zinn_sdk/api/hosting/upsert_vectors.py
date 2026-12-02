from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.vector_upsert_request import VectorUpsertRequest
from ...models.vector_upsert_result import VectorUpsertResult
from ...types import Response


def _get_kwargs(
    index_id: UUID,
    *,
    body: VectorUpsertRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/vector/indexes/{index_id}/vectors".format(
            index_id=quote(str(index_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | VectorUpsertResult | None:
    if response.status_code == 200:
        response_200 = VectorUpsertResult.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | VectorUpsertResult]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    index_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: VectorUpsertRequest,
) -> Response[Error | VectorUpsertResult]:
    """Insert or replace vectors.

     Writes vectors by your own id: an id already in the index is replaced, not duplicated. Every vector
    must carry exactly `dimension` values. Refused when the write would take the organisation past its
    `vector_index_gb` allowance. Requires `vector.manage`.

    Args:
        index_id (UUID):
        body (VectorUpsertRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | VectorUpsertResult]
    """

    kwargs = _get_kwargs(
        index_id=index_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    index_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: VectorUpsertRequest,
) -> Error | VectorUpsertResult | None:
    """Insert or replace vectors.

     Writes vectors by your own id: an id already in the index is replaced, not duplicated. Every vector
    must carry exactly `dimension` values. Refused when the write would take the organisation past its
    `vector_index_gb` allowance. Requires `vector.manage`.

    Args:
        index_id (UUID):
        body (VectorUpsertRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | VectorUpsertResult
    """

    return sync_detailed(
        index_id=index_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    index_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: VectorUpsertRequest,
) -> Response[Error | VectorUpsertResult]:
    """Insert or replace vectors.

     Writes vectors by your own id: an id already in the index is replaced, not duplicated. Every vector
    must carry exactly `dimension` values. Refused when the write would take the organisation past its
    `vector_index_gb` allowance. Requires `vector.manage`.

    Args:
        index_id (UUID):
        body (VectorUpsertRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | VectorUpsertResult]
    """

    kwargs = _get_kwargs(
        index_id=index_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    index_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: VectorUpsertRequest,
) -> Error | VectorUpsertResult | None:
    """Insert or replace vectors.

     Writes vectors by your own id: an id already in the index is replaced, not duplicated. Every vector
    must carry exactly `dimension` values. Refused when the write would take the organisation past its
    `vector_index_gb` allowance. Requires `vector.manage`.

    Args:
        index_id (UUID):
        body (VectorUpsertRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | VectorUpsertResult
    """

    return (
        await asyncio_detailed(
            index_id=index_id,
            client=client,
            body=body,
        )
    ).parsed
