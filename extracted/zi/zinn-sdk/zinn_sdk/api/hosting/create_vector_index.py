from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.vector_index import VectorIndex
from ...models.vector_index_write import VectorIndexWrite
from ...types import Response


def _get_kwargs(
    *,
    body: VectorIndexWrite,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/vector/indexes",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | VectorIndex | None:
    if response.status_code == 201:
        response_201 = VectorIndex.from_dict(response.json())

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | VectorIndex]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: VectorIndexWrite,
) -> Response[Error | VectorIndex]:
    """Create a vector index.

     Creates an index of a fixed width and distance function. `dimension` is whatever your embedding
    model emits, from 1 to 3072 — it does not have to be a round number, and a width we do not store
    natively is held exactly rather than approximately. A caller in more than one organisation who
    selects none (`X-Zinn-Org` or `?org_id=`) gets `422` and nothing is created.

    Above 2000 dimensions the index is stored at half precision, because pgvector's HNSW index does not
    accept a full-precision column wider than that. Requires `vector.manage`, and is refused if the
    plan's `vector_indexes` allowance is full.

    Args:
        body (VectorIndexWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | VectorIndex]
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
    body: VectorIndexWrite,
) -> Error | VectorIndex | None:
    """Create a vector index.

     Creates an index of a fixed width and distance function. `dimension` is whatever your embedding
    model emits, from 1 to 3072 — it does not have to be a round number, and a width we do not store
    natively is held exactly rather than approximately. A caller in more than one organisation who
    selects none (`X-Zinn-Org` or `?org_id=`) gets `422` and nothing is created.

    Above 2000 dimensions the index is stored at half precision, because pgvector's HNSW index does not
    accept a full-precision column wider than that. Requires `vector.manage`, and is refused if the
    plan's `vector_indexes` allowance is full.

    Args:
        body (VectorIndexWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | VectorIndex
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: VectorIndexWrite,
) -> Response[Error | VectorIndex]:
    """Create a vector index.

     Creates an index of a fixed width and distance function. `dimension` is whatever your embedding
    model emits, from 1 to 3072 — it does not have to be a round number, and a width we do not store
    natively is held exactly rather than approximately. A caller in more than one organisation who
    selects none (`X-Zinn-Org` or `?org_id=`) gets `422` and nothing is created.

    Above 2000 dimensions the index is stored at half precision, because pgvector's HNSW index does not
    accept a full-precision column wider than that. Requires `vector.manage`, and is refused if the
    plan's `vector_indexes` allowance is full.

    Args:
        body (VectorIndexWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | VectorIndex]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: VectorIndexWrite,
) -> Error | VectorIndex | None:
    """Create a vector index.

     Creates an index of a fixed width and distance function. `dimension` is whatever your embedding
    model emits, from 1 to 3072 — it does not have to be a round number, and a width we do not store
    natively is held exactly rather than approximately. A caller in more than one organisation who
    selects none (`X-Zinn-Org` or `?org_id=`) gets `422` and nothing is created.

    Above 2000 dimensions the index is stored at half precision, because pgvector's HNSW index does not
    accept a full-precision column wider than that. Requires `vector.manage`, and is refused if the
    plan's `vector_indexes` allowance is full.

    Args:
        body (VectorIndexWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | VectorIndex
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
