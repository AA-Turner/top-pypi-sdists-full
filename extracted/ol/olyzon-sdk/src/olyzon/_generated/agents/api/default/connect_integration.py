from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.connect_request import ConnectRequest
from ...models.connect_started import ConnectStarted
from ...models.forbidden import Forbidden
from ...models.invalid_request import InvalidRequest
from ...models.not_found import NotFound
from ...models.server_error import ServerError
from ...models.unauthorized import Unauthorized
from ...types import UNSET, Response


def _get_kwargs(
    slug: str,
    *,
    body: ConnectRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/integrations/composio/{slug}/connect".format(
            slug=quote(str(slug), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> ConnectStarted | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized | None:
    if response.status_code == 200:
        response_200 = ConnectStarted.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = InvalidRequest.from_dict(response.json())

        return response_400

    if response.status_code == 401:
        response_401 = Unauthorized.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Forbidden.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = NotFound.from_dict(response.json())

        return response_404

    if response.status_code == 500:
        response_500 = ServerError.from_dict(response.json())

        return response_500

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[ConnectStarted | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    slug: str,
    *,
    client: AuthenticatedClient | Client,
    body: ConnectRequest,
) -> Response[ConnectStarted | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized]:
    """Starts connecting one of the session's person's accounts to a toolkit:
    open `redirectUrl`, then read the toolkit again. Connecting again adds an
    account. 404 for an unknown toolkit, 400 for one that needs no account.
    Only a person signed in themselves connects, never a key, a grant or an
    AI client (policies/guards.cedar, service-mcp.cedar).

    Args:
        slug (str): A toolkit's slug, as Composio names it: `gmail`, `googlecalendar`.
        body (ConnectRequest): Where the person goes back to once the connection is made.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ConnectStarted | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized]
    """

    kwargs = _get_kwargs(
        slug=slug,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    slug: str,
    *,
    client: AuthenticatedClient | Client,
    body: ConnectRequest,
) -> ConnectStarted | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized | None:
    """Starts connecting one of the session's person's accounts to a toolkit:
    open `redirectUrl`, then read the toolkit again. Connecting again adds an
    account. 404 for an unknown toolkit, 400 for one that needs no account.
    Only a person signed in themselves connects, never a key, a grant or an
    AI client (policies/guards.cedar, service-mcp.cedar).

    Args:
        slug (str): A toolkit's slug, as Composio names it: `gmail`, `googlecalendar`.
        body (ConnectRequest): Where the person goes back to once the connection is made.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ConnectStarted | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized
    """

    return sync_detailed(
        slug=slug,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    slug: str,
    *,
    client: AuthenticatedClient | Client,
    body: ConnectRequest,
) -> Response[ConnectStarted | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized]:
    """Starts connecting one of the session's person's accounts to a toolkit:
    open `redirectUrl`, then read the toolkit again. Connecting again adds an
    account. 404 for an unknown toolkit, 400 for one that needs no account.
    Only a person signed in themselves connects, never a key, a grant or an
    AI client (policies/guards.cedar, service-mcp.cedar).

    Args:
        slug (str): A toolkit's slug, as Composio names it: `gmail`, `googlecalendar`.
        body (ConnectRequest): Where the person goes back to once the connection is made.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ConnectStarted | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized]
    """

    kwargs = _get_kwargs(
        slug=slug,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    slug: str,
    *,
    client: AuthenticatedClient | Client,
    body: ConnectRequest,
) -> ConnectStarted | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized | None:
    """Starts connecting one of the session's person's accounts to a toolkit:
    open `redirectUrl`, then read the toolkit again. Connecting again adds an
    account. 404 for an unknown toolkit, 400 for one that needs no account.
    Only a person signed in themselves connects, never a key, a grant or an
    AI client (policies/guards.cedar, service-mcp.cedar).

    Args:
        slug (str): A toolkit's slug, as Composio names it: `gmail`, `googlecalendar`.
        body (ConnectRequest): Where the person goes back to once the connection is made.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ConnectStarted | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized
    """

    return (
        await asyncio_detailed(
            slug=slug,
            client=client,
            body=body,
        )
    ).parsed
