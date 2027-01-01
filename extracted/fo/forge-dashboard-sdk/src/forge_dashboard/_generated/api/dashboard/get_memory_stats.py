from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ...client import AuthenticatedClient, Client
from ...types import Response, UNSET
from ... import errors

from ...models.error import Error
from ...models.memory_stats import MemoryStats
from typing import cast



def _get_kwargs(
    
) -> dict[str, Any]:
    

    

    

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/api/v1/stats/memory",
    }


    return _kwargs



def _parse_response(*, client: AuthenticatedClient | Client, response: httpx2.Response) -> Error | MemoryStats | None:
    if response.status_code == 200:
        response_200 = MemoryStats.from_dict(response.json())



        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())



        return response_401

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx2.Response) -> Response[Error | MemoryStats]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,

) -> Response[Error | MemoryStats]:
    """ What the server holds in memory

     Reports the Go runtime's memory figures and the size of each large
    in-memory store, so a memory reading can be traced to what holds it.

    `runtime` is read from `runtime/metrics`: the live heap after the
    last collection, heap objects, the heap in use and released, stacks,
    collections finished, the latest pause and the soft limit.
    `headroomBytes` is the heap in use less the live heap, the part
    a collection could still free or that is lost to span slack.
    `residentBytes` bounds what the runtime keeps in physical memory.

    `owners` lists the large stores the server keeps, biggest first, each
    with its entry count and bytes. A store counted exactly says so with
    `approximate: false`. Others are estimates from a size per entry, and
    compare against `heapLiveBytes` to see how much the list explains.
    Stores of other packages that are not listed are part of the gap.

    The reading is of memory the process already has. It forces no
    collection and calls no forge.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MemoryStats]
     """


    kwargs = _get_kwargs(
        
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)

def sync(
    *,
    client: AuthenticatedClient,

) -> Error | MemoryStats | None:
    """ What the server holds in memory

     Reports the Go runtime's memory figures and the size of each large
    in-memory store, so a memory reading can be traced to what holds it.

    `runtime` is read from `runtime/metrics`: the live heap after the
    last collection, heap objects, the heap in use and released, stacks,
    collections finished, the latest pause and the soft limit.
    `headroomBytes` is the heap in use less the live heap, the part
    a collection could still free or that is lost to span slack.
    `residentBytes` bounds what the runtime keeps in physical memory.

    `owners` lists the large stores the server keeps, biggest first, each
    with its entry count and bytes. A store counted exactly says so with
    `approximate: false`. Others are estimates from a size per entry, and
    compare against `heapLiveBytes` to see how much the list explains.
    Stores of other packages that are not listed are part of the gap.

    The reading is of memory the process already has. It forces no
    collection and calls no forge.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MemoryStats
     """


    return sync_detailed(
        client=client,

    ).parsed

async def asyncio_detailed(
    *,
    client: AuthenticatedClient,

) -> Response[Error | MemoryStats]:
    """ What the server holds in memory

     Reports the Go runtime's memory figures and the size of each large
    in-memory store, so a memory reading can be traced to what holds it.

    `runtime` is read from `runtime/metrics`: the live heap after the
    last collection, heap objects, the heap in use and released, stacks,
    collections finished, the latest pause and the soft limit.
    `headroomBytes` is the heap in use less the live heap, the part
    a collection could still free or that is lost to span slack.
    `residentBytes` bounds what the runtime keeps in physical memory.

    `owners` lists the large stores the server keeps, biggest first, each
    with its entry count and bytes. A store counted exactly says so with
    `approximate: false`. Others are estimates from a size per entry, and
    compare against `heapLiveBytes` to see how much the list explains.
    Stores of other packages that are not listed are part of the gap.

    The reading is of memory the process already has. It forces no
    collection and calls no forge.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MemoryStats]
     """


    kwargs = _get_kwargs(
        
    )

    response = await client.get_async_httpx_client().request(
        **kwargs
    )

    return _build_response(client=client, response=response)

async def asyncio(
    *,
    client: AuthenticatedClient,

) -> Error | MemoryStats | None:
    """ What the server holds in memory

     Reports the Go runtime's memory figures and the size of each large
    in-memory store, so a memory reading can be traced to what holds it.

    `runtime` is read from `runtime/metrics`: the live heap after the
    last collection, heap objects, the heap in use and released, stacks,
    collections finished, the latest pause and the soft limit.
    `headroomBytes` is the heap in use less the live heap, the part
    a collection could still free or that is lost to span slack.
    `residentBytes` bounds what the runtime keeps in physical memory.

    `owners` lists the large stores the server keeps, biggest first, each
    with its entry count and bytes. A store counted exactly says so with
    `approximate: false`. Others are estimates from a size per entry, and
    compare against `heapLiveBytes` to see how much the list explains.
    Stores of other packages that are not listed are part of the gap.

    The reading is of memory the process already has. It forces no
    collection and calls no forge.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MemoryStats
     """


    return (await asyncio_detailed(
        client=client,

    )).parsed
