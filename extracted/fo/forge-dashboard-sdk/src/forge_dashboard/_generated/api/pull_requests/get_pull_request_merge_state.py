from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ...client import AuthenticatedClient, Client
from ...types import Response, UNSET
from ... import errors

from ...models.error import Error
from ...models.forge import Forge
from ...models.merge_facts import MergeFacts
from typing import cast



def _get_kwargs(
    *,
    forge: Forge,
    full_name: str,
    number: int,

) -> dict[str, Any]:
    

    

    params: dict[str, Any] = {}

    json_forge = forge.value
    params["forge"] = json_forge

    params["fullName"] = full_name

    params["number"] = number


    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}


    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/api/v1/pull-requests/merge-state",
        "params": params,
    }


    return _kwargs



def _parse_response(*, client: AuthenticatedClient | Client, response: httpx2.Response) -> Error | MergeFacts | None:
    if response.status_code == 200:
        response_200 = MergeFacts.from_dict(response.json())



        return response_200

    if response.status_code == 400:
        response_400 = Error.from_dict(response.json())



        return response_400

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())



        return response_401

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx2.Response) -> Response[Error | MergeFacts]:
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
    number: int,

) -> Response[Error | MergeFacts]:
    """ Say why a pull request is on a wait chip

     The facts behind a "Status unknown", "Checking for conflicts" or
    "Waiting for CI" chip: the state the pull request is held in, the
    forge's raw mergeability and merge-state values, the head commit and
    how long the state has held. Answered from what the dashboard's own
    refreshes saw, with no forge call. The same facts go to the server log
    at debug level, one line per change.

    `mergeability` and `mergeState` are the forge's words, unmapped.
    GitHub reports its `mergeStateStatus` in `mergeState` and nothing in
    `mergeability`. Forgejo reports its mergeable flag in `mergeability`
    and, in `mergeState`, whether the base branch moved past the merge base
    (`base_moved` or `base_unmoved`).

    A pull request on no wait chip, or one the dashboard doesn't list,
    answers 200 with `held: false` and an `explanation`, not an empty body.

    Args:
        forge (Forge):
        full_name (str):
        number (int):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MergeFacts]
     """


    kwargs = _get_kwargs(
        forge=forge,
full_name=full_name,
number=number,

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
    number: int,

) -> Error | MergeFacts | None:
    """ Say why a pull request is on a wait chip

     The facts behind a "Status unknown", "Checking for conflicts" or
    "Waiting for CI" chip: the state the pull request is held in, the
    forge's raw mergeability and merge-state values, the head commit and
    how long the state has held. Answered from what the dashboard's own
    refreshes saw, with no forge call. The same facts go to the server log
    at debug level, one line per change.

    `mergeability` and `mergeState` are the forge's words, unmapped.
    GitHub reports its `mergeStateStatus` in `mergeState` and nothing in
    `mergeability`. Forgejo reports its mergeable flag in `mergeability`
    and, in `mergeState`, whether the base branch moved past the merge base
    (`base_moved` or `base_unmoved`).

    A pull request on no wait chip, or one the dashboard doesn't list,
    answers 200 with `held: false` and an `explanation`, not an empty body.

    Args:
        forge (Forge):
        full_name (str):
        number (int):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MergeFacts
     """


    return sync_detailed(
        client=client,
forge=forge,
full_name=full_name,
number=number,

    ).parsed

async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
    forge: Forge,
    full_name: str,
    number: int,

) -> Response[Error | MergeFacts]:
    """ Say why a pull request is on a wait chip

     The facts behind a "Status unknown", "Checking for conflicts" or
    "Waiting for CI" chip: the state the pull request is held in, the
    forge's raw mergeability and merge-state values, the head commit and
    how long the state has held. Answered from what the dashboard's own
    refreshes saw, with no forge call. The same facts go to the server log
    at debug level, one line per change.

    `mergeability` and `mergeState` are the forge's words, unmapped.
    GitHub reports its `mergeStateStatus` in `mergeState` and nothing in
    `mergeability`. Forgejo reports its mergeable flag in `mergeability`
    and, in `mergeState`, whether the base branch moved past the merge base
    (`base_moved` or `base_unmoved`).

    A pull request on no wait chip, or one the dashboard doesn't list,
    answers 200 with `held: false` and an `explanation`, not an empty body.

    Args:
        forge (Forge):
        full_name (str):
        number (int):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MergeFacts]
     """


    kwargs = _get_kwargs(
        forge=forge,
full_name=full_name,
number=number,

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
    number: int,

) -> Error | MergeFacts | None:
    """ Say why a pull request is on a wait chip

     The facts behind a "Status unknown", "Checking for conflicts" or
    "Waiting for CI" chip: the state the pull request is held in, the
    forge's raw mergeability and merge-state values, the head commit and
    how long the state has held. Answered from what the dashboard's own
    refreshes saw, with no forge call. The same facts go to the server log
    at debug level, one line per change.

    `mergeability` and `mergeState` are the forge's words, unmapped.
    GitHub reports its `mergeStateStatus` in `mergeState` and nothing in
    `mergeability`. Forgejo reports its mergeable flag in `mergeability`
    and, in `mergeState`, whether the base branch moved past the merge base
    (`base_moved` or `base_unmoved`).

    A pull request on no wait chip, or one the dashboard doesn't list,
    answers 200 with `held: false` and an `explanation`, not an empty body.

    Args:
        forge (Forge):
        full_name (str):
        number (int):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MergeFacts
     """


    return (await asyncio_detailed(
        client=client,
forge=forge,
full_name=full_name,
number=number,

    )).parsed
