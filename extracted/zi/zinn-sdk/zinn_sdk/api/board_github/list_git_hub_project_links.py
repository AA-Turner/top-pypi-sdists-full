from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.git_hub_project_link_page import GitHubProjectLinkPage
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    board_id: UUID | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_board_id: str | Unset = UNSET
    if not isinstance(board_id, Unset):
        json_board_id = str(board_id)
    params["board_id"] = json_board_id

    params["cursor"] = cursor

    params["limit"] = limit

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/board-github/links",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | GitHubProjectLinkPage | None:
    if response.status_code == 200:
        response_200 = GitHubProjectLinkPage.from_dict(response.json())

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
) -> Response[Error | GitHubProjectLinkPage]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    board_id: UUID | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[Error | GitHubProjectLinkPage]:
    """The GitHub Projects this organisation has connected.

     Each row carries `webhook_state`, which is the honest answer to *"is GitHub pushing changes at us,
    or are we polling?"*. It has three outcomes and not two: `automatic` (we created the hook), `manual`
    (GitHub would not let us, so the customer creates it and we hand them the URL and secret) and
    `failed`. `manual` is the commonest and is an instruction, not an error — creating an organisation
    webhook needs a permission most customers will not grant. The five-minute reconciliation sweep
    covers a project in every state, so this decides latency and never correctness.

    Args:
        board_id (UUID | Unset):
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GitHubProjectLinkPage]
    """

    kwargs = _get_kwargs(
        board_id=board_id,
        cursor=cursor,
        limit=limit,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    board_id: UUID | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Error | GitHubProjectLinkPage | None:
    """The GitHub Projects this organisation has connected.

     Each row carries `webhook_state`, which is the honest answer to *"is GitHub pushing changes at us,
    or are we polling?"*. It has three outcomes and not two: `automatic` (we created the hook), `manual`
    (GitHub would not let us, so the customer creates it and we hand them the URL and secret) and
    `failed`. `manual` is the commonest and is an instruction, not an error — creating an organisation
    webhook needs a permission most customers will not grant. The five-minute reconciliation sweep
    covers a project in every state, so this decides latency and never correctness.

    Args:
        board_id (UUID | Unset):
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GitHubProjectLinkPage
    """

    return sync_detailed(
        client=client,
        board_id=board_id,
        cursor=cursor,
        limit=limit,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    board_id: UUID | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[Error | GitHubProjectLinkPage]:
    """The GitHub Projects this organisation has connected.

     Each row carries `webhook_state`, which is the honest answer to *"is GitHub pushing changes at us,
    or are we polling?"*. It has three outcomes and not two: `automatic` (we created the hook), `manual`
    (GitHub would not let us, so the customer creates it and we hand them the URL and secret) and
    `failed`. `manual` is the commonest and is an instruction, not an error — creating an organisation
    webhook needs a permission most customers will not grant. The five-minute reconciliation sweep
    covers a project in every state, so this decides latency and never correctness.

    Args:
        board_id (UUID | Unset):
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GitHubProjectLinkPage]
    """

    kwargs = _get_kwargs(
        board_id=board_id,
        cursor=cursor,
        limit=limit,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    board_id: UUID | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Error | GitHubProjectLinkPage | None:
    """The GitHub Projects this organisation has connected.

     Each row carries `webhook_state`, which is the honest answer to *"is GitHub pushing changes at us,
    or are we polling?"*. It has three outcomes and not two: `automatic` (we created the hook), `manual`
    (GitHub would not let us, so the customer creates it and we hand them the URL and secret) and
    `failed`. `manual` is the commonest and is an instruction, not an error — creating an organisation
    webhook needs a permission most customers will not grant. The five-minute reconciliation sweep
    covers a project in every state, so this decides latency and never correctness.

    Args:
        board_id (UUID | Unset):
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GitHubProjectLinkPage
    """

    return (
        await asyncio_detailed(
            client=client,
            board_id=board_id,
            cursor=cursor,
            limit=limit,
        )
    ).parsed
