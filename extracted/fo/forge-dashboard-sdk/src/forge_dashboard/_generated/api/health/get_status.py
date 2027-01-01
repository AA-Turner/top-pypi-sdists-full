from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ...client import AuthenticatedClient, Client
from ...types import Response, UNSET
from ... import errors

from ...models.status import Status
from typing import cast



def _get_kwargs(
    
) -> dict[str, Any]:
    

    

    

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/api/v1/status",
    }


    return _kwargs



def _parse_response(*, client: AuthenticatedClient | Client, response: httpx2.Response) -> Status | None:
    if response.status_code == 200:
        response_200 = Status.from_dict(response.json())



        return response_200

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx2.Response) -> Response[Status]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,

) -> Response[Status]:
    """ Whether the service is starting, ready or stopping

     Answers without a session or token, and without a call to either
    forge or a read of the database, so a page can poll it cheaply while
    the service restarts. It says which part of its life the server is in,
    and which release it runs. It is never cached: every answer is read
    fresh from the running process.

    `starting` holds until the first live read of the forges since this
    process started has finished, whether each forge answered or failed,
    or until the grace `/readyz` allows for that first read has run out,
    so a stuck read can't hold the phase for good. A server that answers
    from its saved snapshot is still `starting` until then. When nothing
    is connected yet there is nothing to read, so the phase is `ready`,
    and connecting a forge later does not turn it back to `starting`.
    `stopping` is set when the shutdown drain begins. A server in that
    phase still answers this request with 200: the body carries the
    phase, where `/readyz` answers 503.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Status]
     """


    kwargs = _get_kwargs(
        
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)

def sync(
    *,
    client: AuthenticatedClient | Client,

) -> Status | None:
    """ Whether the service is starting, ready or stopping

     Answers without a session or token, and without a call to either
    forge or a read of the database, so a page can poll it cheaply while
    the service restarts. It says which part of its life the server is in,
    and which release it runs. It is never cached: every answer is read
    fresh from the running process.

    `starting` holds until the first live read of the forges since this
    process started has finished, whether each forge answered or failed,
    or until the grace `/readyz` allows for that first read has run out,
    so a stuck read can't hold the phase for good. A server that answers
    from its saved snapshot is still `starting` until then. When nothing
    is connected yet there is nothing to read, so the phase is `ready`,
    and connecting a forge later does not turn it back to `starting`.
    `stopping` is set when the shutdown drain begins. A server in that
    phase still answers this request with 200: the body carries the
    phase, where `/readyz` answers 503.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Status
     """


    return sync_detailed(
        client=client,

    ).parsed

async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,

) -> Response[Status]:
    """ Whether the service is starting, ready or stopping

     Answers without a session or token, and without a call to either
    forge or a read of the database, so a page can poll it cheaply while
    the service restarts. It says which part of its life the server is in,
    and which release it runs. It is never cached: every answer is read
    fresh from the running process.

    `starting` holds until the first live read of the forges since this
    process started has finished, whether each forge answered or failed,
    or until the grace `/readyz` allows for that first read has run out,
    so a stuck read can't hold the phase for good. A server that answers
    from its saved snapshot is still `starting` until then. When nothing
    is connected yet there is nothing to read, so the phase is `ready`,
    and connecting a forge later does not turn it back to `starting`.
    `stopping` is set when the shutdown drain begins. A server in that
    phase still answers this request with 200: the body carries the
    phase, where `/readyz` answers 503.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Status]
     """


    kwargs = _get_kwargs(
        
    )

    response = await client.get_async_httpx_client().request(
        **kwargs
    )

    return _build_response(client=client, response=response)

async def asyncio(
    *,
    client: AuthenticatedClient | Client,

) -> Status | None:
    """ Whether the service is starting, ready or stopping

     Answers without a session or token, and without a call to either
    forge or a read of the database, so a page can poll it cheaply while
    the service restarts. It says which part of its life the server is in,
    and which release it runs. It is never cached: every answer is read
    fresh from the running process.

    `starting` holds until the first live read of the forges since this
    process started has finished, whether each forge answered or failed,
    or until the grace `/readyz` allows for that first read has run out,
    so a stuck read can't hold the phase for good. A server that answers
    from its saved snapshot is still `starting` until then. When nothing
    is connected yet there is nothing to read, so the phase is `ready`,
    and connecting a forge later does not turn it back to `starting`.
    `stopping` is set when the shutdown drain begins. A server in that
    phase still answers this request with 200: the body carries the
    phase, where `/readyz` answers 503.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Status
     """


    return (await asyncio_detailed(
        client=client,

    )).parsed
