from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ...client import AuthenticatedClient, Client
from ...types import Response, UNSET
from ... import errors

from ...models.error import Error
from ...models.reference_states import ReferenceStates
from ...models.reference_states_request import ReferenceStatesRequest
from typing import cast



def _get_kwargs(
    *,
    body: ReferenceStatesRequest,

) -> dict[str, Any]:
    headers: dict[str, Any] = {}


    

    

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/api/v1/references/states",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs



def _parse_response(*, client: AuthenticatedClient | Client, response: httpx2.Response) -> Error | ReferenceStates | None:
    if response.status_code == 200:
        response_200 = ReferenceStates.from_dict(response.json())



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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx2.Response) -> Response[Error | ReferenceStates]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,
    body: ReferenceStatesRequest,

) -> Response[Error | ReferenceStates]:
    """ Read what the dashboard already knows of the state of many issues and pull requests

     Answers for each `{forge, repo, number}` asked whether the dashboard
    already knows the item is `open`, `closed` or `merged`, or does not
    (`unknown`). A page that lists many numbers, such as the release history
    or the branches overview, asks once for the lot and strikes through
    the ones that are done.

    The answer comes only from what the server holds: the open items of
    the last poll, the issues closed in the last 90 days, and a read of the
    item the server kept that its webhooks still vouch for (see
    `GET /api/v1/issues/details`). It never reads a forge, so a long list
    costs no forge request, and an item it holds nothing about is
    `unknown`. A reader draws `unknown` as an open item and never as a
    closed one.

    `merged` is only ever a pull request. A pull request closed without
    merging is `closed`. The answer lists the items in the order asked,
    one entry for each, and `unknown` for a repository the dashboard does
    not follow, so a request can't be used to probe one.

    Args:
        body (ReferenceStatesRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ReferenceStates]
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
    body: ReferenceStatesRequest,

) -> Error | ReferenceStates | None:
    """ Read what the dashboard already knows of the state of many issues and pull requests

     Answers for each `{forge, repo, number}` asked whether the dashboard
    already knows the item is `open`, `closed` or `merged`, or does not
    (`unknown`). A page that lists many numbers, such as the release history
    or the branches overview, asks once for the lot and strikes through
    the ones that are done.

    The answer comes only from what the server holds: the open items of
    the last poll, the issues closed in the last 90 days, and a read of the
    item the server kept that its webhooks still vouch for (see
    `GET /api/v1/issues/details`). It never reads a forge, so a long list
    costs no forge request, and an item it holds nothing about is
    `unknown`. A reader draws `unknown` as an open item and never as a
    closed one.

    `merged` is only ever a pull request. A pull request closed without
    merging is `closed`. The answer lists the items in the order asked,
    one entry for each, and `unknown` for a repository the dashboard does
    not follow, so a request can't be used to probe one.

    Args:
        body (ReferenceStatesRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ReferenceStates
     """


    return sync_detailed(
        client=client,
body=body,

    ).parsed

async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
    body: ReferenceStatesRequest,

) -> Response[Error | ReferenceStates]:
    """ Read what the dashboard already knows of the state of many issues and pull requests

     Answers for each `{forge, repo, number}` asked whether the dashboard
    already knows the item is `open`, `closed` or `merged`, or does not
    (`unknown`). A page that lists many numbers, such as the release history
    or the branches overview, asks once for the lot and strikes through
    the ones that are done.

    The answer comes only from what the server holds: the open items of
    the last poll, the issues closed in the last 90 days, and a read of the
    item the server kept that its webhooks still vouch for (see
    `GET /api/v1/issues/details`). It never reads a forge, so a long list
    costs no forge request, and an item it holds nothing about is
    `unknown`. A reader draws `unknown` as an open item and never as a
    closed one.

    `merged` is only ever a pull request. A pull request closed without
    merging is `closed`. The answer lists the items in the order asked,
    one entry for each, and `unknown` for a repository the dashboard does
    not follow, so a request can't be used to probe one.

    Args:
        body (ReferenceStatesRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ReferenceStates]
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
    body: ReferenceStatesRequest,

) -> Error | ReferenceStates | None:
    """ Read what the dashboard already knows of the state of many issues and pull requests

     Answers for each `{forge, repo, number}` asked whether the dashboard
    already knows the item is `open`, `closed` or `merged`, or does not
    (`unknown`). A page that lists many numbers, such as the release history
    or the branches overview, asks once for the lot and strikes through
    the ones that are done.

    The answer comes only from what the server holds: the open items of
    the last poll, the issues closed in the last 90 days, and a read of the
    item the server kept that its webhooks still vouch for (see
    `GET /api/v1/issues/details`). It never reads a forge, so a long list
    costs no forge request, and an item it holds nothing about is
    `unknown`. A reader draws `unknown` as an open item and never as a
    closed one.

    `merged` is only ever a pull request. A pull request closed without
    merging is `closed`. The answer lists the items in the order asked,
    one entry for each, and `unknown` for a repository the dashboard does
    not follow, so a request can't be used to probe one.

    Args:
        body (ReferenceStatesRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ReferenceStates
     """


    return (await asyncio_detailed(
        client=client,
body=body,

    )).parsed
