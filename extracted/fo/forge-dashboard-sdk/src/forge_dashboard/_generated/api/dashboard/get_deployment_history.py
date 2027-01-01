from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ...client import AuthenticatedClient, Client
from ...types import Response, UNSET
from ... import errors

from ...models.deployment_history import DeploymentHistory
from ...models.error import Error
from ...models.forge import Forge
from ...models.rate_limited_error import RateLimitedError
from typing import cast



def _get_kwargs(
    *,
    forge: Forge,
    full_name: str,
    environment: str,

) -> dict[str, Any]:
    

    

    params: dict[str, Any] = {}

    json_forge = forge.value
    params["forge"] = json_forge

    params["fullName"] = full_name

    params["environment"] = environment


    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}


    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/api/v1/environments/deployments",
        "params": params,
    }


    return _kwargs



def _parse_response(*, client: AuthenticatedClient | Client, response: httpx2.Response) -> DeploymentHistory | Error | RateLimitedError | None:
    if response.status_code == 200:
        response_200 = DeploymentHistory.from_dict(response.json())



        return response_200

    if response.status_code == 400:
        response_400 = Error.from_dict(response.json())



        return response_400

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())



        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())



        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())



        return response_404

    if response.status_code == 429:
        response_429 = RateLimitedError.from_dict(response.json())



        return response_429

    if response.status_code == 502:
        response_502 = Error.from_dict(response.json())



        return response_502

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx2.Response) -> Response[DeploymentHistory | Error | RateLimitedError]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,
    forge: Forge,
    full_name: str,
    environment: str,

) -> Response[DeploymentHistory | Error | RateLimitedError]:
    """ List one environment's recent deployments, on demand

     The newest deployments (at most 30) of one environment of one GitHub
    repository, newest first. Fetched live on every call, never as part of
    GET /api/v1/main-branches' snapshot: that reads a repository's newest 50
    deployments, shared between all its environments.

    One GraphQL query, plus one REST request when the newest deployment is
    waiting, to see whether it needs a reviewer.

    `at` is when a deployment succeeded or failed, not when a later one
    replaced it. An abandoned deployment is left out, as is an unfinished
    one that a newer deployment has passed, and a replaced one that never
    succeeded. An environment with no deployments, or one that doesn't
    exist, answers an empty list.

    Only repositories on the board are read; any other answers 404 and the
    forge isn't asked.

    Args:
        forge (Forge):
        full_name (str):
        environment (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DeploymentHistory | Error | RateLimitedError]
     """


    kwargs = _get_kwargs(
        forge=forge,
full_name=full_name,
environment=environment,

    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)

def sync(
    *,
    client: AuthenticatedClient,
    forge: Forge,
    full_name: str,
    environment: str,

) -> DeploymentHistory | Error | RateLimitedError | None:
    """ List one environment's recent deployments, on demand

     The newest deployments (at most 30) of one environment of one GitHub
    repository, newest first. Fetched live on every call, never as part of
    GET /api/v1/main-branches' snapshot: that reads a repository's newest 50
    deployments, shared between all its environments.

    One GraphQL query, plus one REST request when the newest deployment is
    waiting, to see whether it needs a reviewer.

    `at` is when a deployment succeeded or failed, not when a later one
    replaced it. An abandoned deployment is left out, as is an unfinished
    one that a newer deployment has passed, and a replaced one that never
    succeeded. An environment with no deployments, or one that doesn't
    exist, answers an empty list.

    Only repositories on the board are read; any other answers 404 and the
    forge isn't asked.

    Args:
        forge (Forge):
        full_name (str):
        environment (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DeploymentHistory | Error | RateLimitedError
     """


    return sync_detailed(
        client=client,
forge=forge,
full_name=full_name,
environment=environment,

    ).parsed

async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
    forge: Forge,
    full_name: str,
    environment: str,

) -> Response[DeploymentHistory | Error | RateLimitedError]:
    """ List one environment's recent deployments, on demand

     The newest deployments (at most 30) of one environment of one GitHub
    repository, newest first. Fetched live on every call, never as part of
    GET /api/v1/main-branches' snapshot: that reads a repository's newest 50
    deployments, shared between all its environments.

    One GraphQL query, plus one REST request when the newest deployment is
    waiting, to see whether it needs a reviewer.

    `at` is when a deployment succeeded or failed, not when a later one
    replaced it. An abandoned deployment is left out, as is an unfinished
    one that a newer deployment has passed, and a replaced one that never
    succeeded. An environment with no deployments, or one that doesn't
    exist, answers an empty list.

    Only repositories on the board are read; any other answers 404 and the
    forge isn't asked.

    Args:
        forge (Forge):
        full_name (str):
        environment (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DeploymentHistory | Error | RateLimitedError]
     """


    kwargs = _get_kwargs(
        forge=forge,
full_name=full_name,
environment=environment,

    )

    response = await client.get_async_httpx_client().request(
        **kwargs
    )

    return _build_response(client=client, response=response)

async def asyncio(
    *,
    client: AuthenticatedClient,
    forge: Forge,
    full_name: str,
    environment: str,

) -> DeploymentHistory | Error | RateLimitedError | None:
    """ List one environment's recent deployments, on demand

     The newest deployments (at most 30) of one environment of one GitHub
    repository, newest first. Fetched live on every call, never as part of
    GET /api/v1/main-branches' snapshot: that reads a repository's newest 50
    deployments, shared between all its environments.

    One GraphQL query, plus one REST request when the newest deployment is
    waiting, to see whether it needs a reviewer.

    `at` is when a deployment succeeded or failed, not when a later one
    replaced it. An abandoned deployment is left out, as is an unfinished
    one that a newer deployment has passed, and a replaced one that never
    succeeded. An environment with no deployments, or one that doesn't
    exist, answers an empty list.

    Only repositories on the board are read; any other answers 404 and the
    forge isn't asked.

    Args:
        forge (Forge):
        full_name (str):
        environment (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DeploymentHistory | Error | RateLimitedError
     """


    return (await asyncio_detailed(
        client=client,
forge=forge,
full_name=full_name,
environment=environment,

    )).parsed
