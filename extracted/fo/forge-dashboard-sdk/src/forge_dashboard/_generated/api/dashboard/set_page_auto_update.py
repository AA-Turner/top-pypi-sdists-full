from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ...client import AuthenticatedClient, Client
from ...types import Response, UNSET
from ... import errors

from ...models.error import Error
from ...models.page_auto_update_outcome import PageAutoUpdateOutcome
from ...models.page_auto_update_request import PageAutoUpdateRequest
from typing import cast



def _get_kwargs(
    *,
    body: PageAutoUpdateRequest,

) -> dict[str, Any]:
    headers: dict[str, Any] = {}


    

    

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/api/v1/pull-requests/auto-update/pages",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs



def _parse_response(*, client: AuthenticatedClient | Client, response: httpx2.Response) -> Any | Error | PageAutoUpdateOutcome | None:
    if response.status_code == 200:
        response_200 = PageAutoUpdateOutcome.from_dict(response.json())



        return response_200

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx2.Response) -> Response[Any | Error | PageAutoUpdateOutcome]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,
    body: PageAutoUpdateRequest,

) -> Response[Any | Error | PageAutoUpdateOutcome]:
    """ Keep every pull request on one page up to date

     Turns one page's auto-update setting on or off: `pullRequests` for the
    pull requests people opened, `bots` for Dependabot's and Renovate's.
    While it is on, the server updates a pull request on that page when it
    falls behind its base branch, or asks its bot to rebase it, new ones
    too and whatever a client filters on. It overrides repositories whose
    auto-update is off and each pull request's own choice, and turning it
    off leaves both as they were. Drafts, release-please pull requests,
    ignored repositories and Dependabot pull requests without commands are
    still left alone. Turning it on starts a pass at once, without waiting
    for the next refresh. Turning `bots` on answers with what it found
    behind. A Dependabot pull request asked to rebase an hour or more ago
    with nothing pushed since, or one Dependabot has pushed to that is
    still behind, is asked once more; a refresh or a webhook never asks
    again. One with a Dependabot request still pending is counted as
    waiting and is not asked. A covered pull request says `page` in
    `autoUpdate.source`, and `pageAutoUpdate` on the dashboard carries both
    settings. Both start off. Idempotent.

    Args:
        body (PageAutoUpdateRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error | PageAutoUpdateOutcome]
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
    body: PageAutoUpdateRequest,

) -> Any | Error | PageAutoUpdateOutcome | None:
    """ Keep every pull request on one page up to date

     Turns one page's auto-update setting on or off: `pullRequests` for the
    pull requests people opened, `bots` for Dependabot's and Renovate's.
    While it is on, the server updates a pull request on that page when it
    falls behind its base branch, or asks its bot to rebase it, new ones
    too and whatever a client filters on. It overrides repositories whose
    auto-update is off and each pull request's own choice, and turning it
    off leaves both as they were. Drafts, release-please pull requests,
    ignored repositories and Dependabot pull requests without commands are
    still left alone. Turning it on starts a pass at once, without waiting
    for the next refresh. Turning `bots` on answers with what it found
    behind. A Dependabot pull request asked to rebase an hour or more ago
    with nothing pushed since, or one Dependabot has pushed to that is
    still behind, is asked once more; a refresh or a webhook never asks
    again. One with a Dependabot request still pending is counted as
    waiting and is not asked. A covered pull request says `page` in
    `autoUpdate.source`, and `pageAutoUpdate` on the dashboard carries both
    settings. Both start off. Idempotent.

    Args:
        body (PageAutoUpdateRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error | PageAutoUpdateOutcome
     """


    return sync_detailed(
        client=client,
body=body,

    ).parsed

async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
    body: PageAutoUpdateRequest,

) -> Response[Any | Error | PageAutoUpdateOutcome]:
    """ Keep every pull request on one page up to date

     Turns one page's auto-update setting on or off: `pullRequests` for the
    pull requests people opened, `bots` for Dependabot's and Renovate's.
    While it is on, the server updates a pull request on that page when it
    falls behind its base branch, or asks its bot to rebase it, new ones
    too and whatever a client filters on. It overrides repositories whose
    auto-update is off and each pull request's own choice, and turning it
    off leaves both as they were. Drafts, release-please pull requests,
    ignored repositories and Dependabot pull requests without commands are
    still left alone. Turning it on starts a pass at once, without waiting
    for the next refresh. Turning `bots` on answers with what it found
    behind. A Dependabot pull request asked to rebase an hour or more ago
    with nothing pushed since, or one Dependabot has pushed to that is
    still behind, is asked once more; a refresh or a webhook never asks
    again. One with a Dependabot request still pending is counted as
    waiting and is not asked. A covered pull request says `page` in
    `autoUpdate.source`, and `pageAutoUpdate` on the dashboard carries both
    settings. Both start off. Idempotent.

    Args:
        body (PageAutoUpdateRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error | PageAutoUpdateOutcome]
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
    body: PageAutoUpdateRequest,

) -> Any | Error | PageAutoUpdateOutcome | None:
    """ Keep every pull request on one page up to date

     Turns one page's auto-update setting on or off: `pullRequests` for the
    pull requests people opened, `bots` for Dependabot's and Renovate's.
    While it is on, the server updates a pull request on that page when it
    falls behind its base branch, or asks its bot to rebase it, new ones
    too and whatever a client filters on. It overrides repositories whose
    auto-update is off and each pull request's own choice, and turning it
    off leaves both as they were. Drafts, release-please pull requests,
    ignored repositories and Dependabot pull requests without commands are
    still left alone. Turning it on starts a pass at once, without waiting
    for the next refresh. Turning `bots` on answers with what it found
    behind. A Dependabot pull request asked to rebase an hour or more ago
    with nothing pushed since, or one Dependabot has pushed to that is
    still behind, is asked once more; a refresh or a webhook never asks
    again. One with a Dependabot request still pending is counted as
    waiting and is not asked. A covered pull request says `page` in
    `autoUpdate.source`, and `pageAutoUpdate` on the dashboard carries both
    settings. Both start off. Idempotent.

    Args:
        body (PageAutoUpdateRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error | PageAutoUpdateOutcome
     """


    return (await asyncio_detailed(
        client=client,
body=body,

    )).parsed
