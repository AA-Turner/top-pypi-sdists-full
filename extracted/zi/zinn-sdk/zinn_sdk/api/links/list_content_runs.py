from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.content_run_page import ContentRunPage
from ...models.content_run_state import ContentRunState
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    state: ContentRunState | Unset = UNSET,
    limit: int | Unset = 50,
    offset: int | Unset = 0,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_state: str | Unset = UNSET
    if not isinstance(state, Unset):
        json_state = state.value

    params["state"] = json_state

    params["limit"] = limit

    params["offset"] = offset

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/content/runs",
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> ContentRunPage | Error | None:
    if response.status_code == 200:
        response_200 = ContentRunPage.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ContentRunPage | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    state: ContentRunState | Unset = UNSET,
    limit: int | Unset = 50,
    offset: int | Unset = 0,
) -> Response[ContentRunPage | Error]:
    """Multi-site AI posting runs.

     Every run this organisation has started, newest first, each with its per-site outcomes. Gated on
    `links.view`.

    A **run** is one *"write this brief and put it on these sites"*. It executes as a durable Temporal
    workflow rather than on a request thread, so a provider outage, a rate limit or a worker restart
    pauses or retries it instead of losing it. The `state` says where it got to; `totals` says how many
    sites worked; `items` says what happened to each one and why.

    Args:
        state (ContentRunState | Unset): Where a run got to. `partial` is a real, honest, terminal
            answer and not a euphemism: some sites published and some did not, nothing is left to try,
            and the failures can be resumed without touching the successes.
        limit (int | Unset):  Default: 50.
        offset (int | Unset):  Default: 0.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ContentRunPage | Error]
    """

    kwargs = _get_kwargs(
        state=state,
        limit=limit,
        offset=offset,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    state: ContentRunState | Unset = UNSET,
    limit: int | Unset = 50,
    offset: int | Unset = 0,
) -> ContentRunPage | Error | None:
    """Multi-site AI posting runs.

     Every run this organisation has started, newest first, each with its per-site outcomes. Gated on
    `links.view`.

    A **run** is one *"write this brief and put it on these sites"*. It executes as a durable Temporal
    workflow rather than on a request thread, so a provider outage, a rate limit or a worker restart
    pauses or retries it instead of losing it. The `state` says where it got to; `totals` says how many
    sites worked; `items` says what happened to each one and why.

    Args:
        state (ContentRunState | Unset): Where a run got to. `partial` is a real, honest, terminal
            answer and not a euphemism: some sites published and some did not, nothing is left to try,
            and the failures can be resumed without touching the successes.
        limit (int | Unset):  Default: 50.
        offset (int | Unset):  Default: 0.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ContentRunPage | Error
    """

    return sync_detailed(
        client=client,
        state=state,
        limit=limit,
        offset=offset,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    state: ContentRunState | Unset = UNSET,
    limit: int | Unset = 50,
    offset: int | Unset = 0,
) -> Response[ContentRunPage | Error]:
    """Multi-site AI posting runs.

     Every run this organisation has started, newest first, each with its per-site outcomes. Gated on
    `links.view`.

    A **run** is one *"write this brief and put it on these sites"*. It executes as a durable Temporal
    workflow rather than on a request thread, so a provider outage, a rate limit or a worker restart
    pauses or retries it instead of losing it. The `state` says where it got to; `totals` says how many
    sites worked; `items` says what happened to each one and why.

    Args:
        state (ContentRunState | Unset): Where a run got to. `partial` is a real, honest, terminal
            answer and not a euphemism: some sites published and some did not, nothing is left to try,
            and the failures can be resumed without touching the successes.
        limit (int | Unset):  Default: 50.
        offset (int | Unset):  Default: 0.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ContentRunPage | Error]
    """

    kwargs = _get_kwargs(
        state=state,
        limit=limit,
        offset=offset,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    state: ContentRunState | Unset = UNSET,
    limit: int | Unset = 50,
    offset: int | Unset = 0,
) -> ContentRunPage | Error | None:
    """Multi-site AI posting runs.

     Every run this organisation has started, newest first, each with its per-site outcomes. Gated on
    `links.view`.

    A **run** is one *"write this brief and put it on these sites"*. It executes as a durable Temporal
    workflow rather than on a request thread, so a provider outage, a rate limit or a worker restart
    pauses or retries it instead of losing it. The `state` says where it got to; `totals` says how many
    sites worked; `items` says what happened to each one and why.

    Args:
        state (ContentRunState | Unset): Where a run got to. `partial` is a real, honest, terminal
            answer and not a euphemism: some sites published and some did not, nothing is left to try,
            and the failures can be resumed without touching the successes.
        limit (int | Unset):  Default: 50.
        offset (int | Unset):  Default: 0.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ContentRunPage | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            state=state,
            limit=limit,
            offset=offset,
        )
    ).parsed
