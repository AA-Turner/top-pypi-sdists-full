from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ...client import AuthenticatedClient, Client
from ...types import Response, UNSET
from ... import errors

from ...models.error import Error
from ...models.forge import Forge
from ...models.rate_limited_error import RateLimitedError
from ...models.runnable_workflows import RunnableWorkflows
from ...types import UNSET, Unset
from typing import cast



def _get_kwargs(
    *,
    forge: Forge,
    full_name: str,
    ref: str | Unset = UNSET,

) -> dict[str, Any]:
    

    

    params: dict[str, Any] = {}

    json_forge = forge.value
    params["forge"] = json_forge

    params["fullName"] = full_name

    params["ref"] = ref


    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}


    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/api/v1/workflows",
        "params": params,
    }


    return _kwargs



def _parse_response(*, client: AuthenticatedClient | Client, response: httpx2.Response) -> Error | RateLimitedError | RunnableWorkflows | None:
    if response.status_code == 200:
        response_200 = RunnableWorkflows.from_dict(response.json())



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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx2.Response) -> Response[Error | RateLimitedError | RunnableWorkflows]:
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
    ref: str | Unset = UNSET,

) -> Response[Error | RateLimitedError | RunnableWorkflows]:
    """ List a repository's workflows that can be run by hand

     The workflows with a `workflow_dispatch` trigger, each with the inputs
    it declares. Ask it before `POST /api/v1/workflows/run`, to offer the
    workflows and ask for their required inputs.

    It is read from the forge on demand: one request for the workflow
    directory on GitHub, up to three on Forgejo (`.forgejo/workflows`,
    then `.gitea/workflows`, then `.github/workflows`, the first that
    exists), plus one for each file that is new or changed since the
    server last read it. A repository with no workflow directory, or a
    `ref` the forge doesn't know, answers an empty list. A file that isn't
    readable YAML, or is over 512 KiB, is left out. At most 100 files are
    read.

    What one workflow returns is bounded: at most 100 inputs and 100
    options an input, and 32 KiB of input text. A longer name or
    description is shortened. A longer input name, option, default or type
    is left out.

    `canRun` is `false` when the GitHub App installation that reads the
    repository is known to lack Actions write access, and `reason` says so.
    It reuses what the server already holds about the installation, asking
    GitHub at most once a minute.

    Args:
        forge (Forge):
        full_name (str):
        ref (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RateLimitedError | RunnableWorkflows]
     """


    kwargs = _get_kwargs(
        forge=forge,
full_name=full_name,
ref=ref,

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
    ref: str | Unset = UNSET,

) -> Error | RateLimitedError | RunnableWorkflows | None:
    """ List a repository's workflows that can be run by hand

     The workflows with a `workflow_dispatch` trigger, each with the inputs
    it declares. Ask it before `POST /api/v1/workflows/run`, to offer the
    workflows and ask for their required inputs.

    It is read from the forge on demand: one request for the workflow
    directory on GitHub, up to three on Forgejo (`.forgejo/workflows`,
    then `.gitea/workflows`, then `.github/workflows`, the first that
    exists), plus one for each file that is new or changed since the
    server last read it. A repository with no workflow directory, or a
    `ref` the forge doesn't know, answers an empty list. A file that isn't
    readable YAML, or is over 512 KiB, is left out. At most 100 files are
    read.

    What one workflow returns is bounded: at most 100 inputs and 100
    options an input, and 32 KiB of input text. A longer name or
    description is shortened. A longer input name, option, default or type
    is left out.

    `canRun` is `false` when the GitHub App installation that reads the
    repository is known to lack Actions write access, and `reason` says so.
    It reuses what the server already holds about the installation, asking
    GitHub at most once a minute.

    Args:
        forge (Forge):
        full_name (str):
        ref (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RateLimitedError | RunnableWorkflows
     """


    return sync_detailed(
        client=client,
forge=forge,
full_name=full_name,
ref=ref,

    ).parsed

async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
    forge: Forge,
    full_name: str,
    ref: str | Unset = UNSET,

) -> Response[Error | RateLimitedError | RunnableWorkflows]:
    """ List a repository's workflows that can be run by hand

     The workflows with a `workflow_dispatch` trigger, each with the inputs
    it declares. Ask it before `POST /api/v1/workflows/run`, to offer the
    workflows and ask for their required inputs.

    It is read from the forge on demand: one request for the workflow
    directory on GitHub, up to three on Forgejo (`.forgejo/workflows`,
    then `.gitea/workflows`, then `.github/workflows`, the first that
    exists), plus one for each file that is new or changed since the
    server last read it. A repository with no workflow directory, or a
    `ref` the forge doesn't know, answers an empty list. A file that isn't
    readable YAML, or is over 512 KiB, is left out. At most 100 files are
    read.

    What one workflow returns is bounded: at most 100 inputs and 100
    options an input, and 32 KiB of input text. A longer name or
    description is shortened. A longer input name, option, default or type
    is left out.

    `canRun` is `false` when the GitHub App installation that reads the
    repository is known to lack Actions write access, and `reason` says so.
    It reuses what the server already holds about the installation, asking
    GitHub at most once a minute.

    Args:
        forge (Forge):
        full_name (str):
        ref (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RateLimitedError | RunnableWorkflows]
     """


    kwargs = _get_kwargs(
        forge=forge,
full_name=full_name,
ref=ref,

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
    ref: str | Unset = UNSET,

) -> Error | RateLimitedError | RunnableWorkflows | None:
    """ List a repository's workflows that can be run by hand

     The workflows with a `workflow_dispatch` trigger, each with the inputs
    it declares. Ask it before `POST /api/v1/workflows/run`, to offer the
    workflows and ask for their required inputs.

    It is read from the forge on demand: one request for the workflow
    directory on GitHub, up to three on Forgejo (`.forgejo/workflows`,
    then `.gitea/workflows`, then `.github/workflows`, the first that
    exists), plus one for each file that is new or changed since the
    server last read it. A repository with no workflow directory, or a
    `ref` the forge doesn't know, answers an empty list. A file that isn't
    readable YAML, or is over 512 KiB, is left out. At most 100 files are
    read.

    What one workflow returns is bounded: at most 100 inputs and 100
    options an input, and 32 KiB of input text. A longer name or
    description is shortened. A longer input name, option, default or type
    is left out.

    `canRun` is `false` when the GitHub App installation that reads the
    repository is known to lack Actions write access, and `reason` says so.
    It reuses what the server already holds about the installation, asking
    GitHub at most once a minute.

    Args:
        forge (Forge):
        full_name (str):
        ref (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RateLimitedError | RunnableWorkflows
     """


    return (await asyncio_detailed(
        client=client,
forge=forge,
full_name=full_name,
ref=ref,

    )).parsed
