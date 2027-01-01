from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ...client import AuthenticatedClient, Client
from ...types import Response, UNSET
from ... import errors

from ...models.error import Error
from ...models.repo_default_request import RepoDefaultRequest
from typing import cast



def _get_kwargs(
    *,
    body: RepoDefaultRequest,

) -> dict[str, Any]:
    headers: dict[str, Any] = {}


    

    

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/api/v1/repos/defaults",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs



def _parse_response(*, client: AuthenticatedClient | Client, response: httpx2.Response) -> Any | Error | None:
    if response.status_code == 204:
        response_204 = cast(Any, None)
        return response_204

    if response.status_code == 400:
        response_400 = Error.from_dict(response.json())



        return response_400

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())



        return response_401

    if response.status_code == 500:
        response_500 = Error.from_dict(response.json())



        return response_500

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx2.Response) -> Response[Any | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,
    body: RepoDefaultRequest,

) -> Response[Any | Error]:
    """ Set the default for one per-repo automation control

     Sets what a repo with no choice of its own follows, for automatic
    branch updates or for rebasing bot pull requests, including repos the
    dashboard first sees later. A repo that keeps its own choice is not
    changed, even when that choice now equals the default. A repo whose
    pull requests are ignored is never turned on by a default, and on a
    forge where rebasing bot pull requests is locked a follower stays off
    until the lock lifts. Both defaults start off on a new install.

    Args:
        body (RepoDefaultRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error]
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
    client: AuthenticatedClient,
    body: RepoDefaultRequest,

) -> Any | Error | None:
    """ Set the default for one per-repo automation control

     Sets what a repo with no choice of its own follows, for automatic
    branch updates or for rebasing bot pull requests, including repos the
    dashboard first sees later. A repo that keeps its own choice is not
    changed, even when that choice now equals the default. A repo whose
    pull requests are ignored is never turned on by a default, and on a
    forge where rebasing bot pull requests is locked a follower stays off
    until the lock lifts. Both defaults start off on a new install.

    Args:
        body (RepoDefaultRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error
     """


    return sync_detailed(
        client=client,
body=body,

    ).parsed

async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
    body: RepoDefaultRequest,

) -> Response[Any | Error]:
    """ Set the default for one per-repo automation control

     Sets what a repo with no choice of its own follows, for automatic
    branch updates or for rebasing bot pull requests, including repos the
    dashboard first sees later. A repo that keeps its own choice is not
    changed, even when that choice now equals the default. A repo whose
    pull requests are ignored is never turned on by a default, and on a
    forge where rebasing bot pull requests is locked a follower stays off
    until the lock lifts. Both defaults start off on a new install.

    Args:
        body (RepoDefaultRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error]
     """


    kwargs = _get_kwargs(
        body=body,

    )

    response = await client.get_async_httpx_client().request(
        **kwargs
    )

    return _build_response(client=client, response=response)

async def asyncio(
    *,
    client: AuthenticatedClient,
    body: RepoDefaultRequest,

) -> Any | Error | None:
    """ Set the default for one per-repo automation control

     Sets what a repo with no choice of its own follows, for automatic
    branch updates or for rebasing bot pull requests, including repos the
    dashboard first sees later. A repo that keeps its own choice is not
    changed, even when that choice now equals the default. A repo whose
    pull requests are ignored is never turned on by a default, and on a
    forge where rebasing bot pull requests is locked a follower stays off
    until the lock lifts. Both defaults start off on a new install.

    Args:
        body (RepoDefaultRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error
     """


    return (await asyncio_detailed(
        client=client,
body=body,

    )).parsed
