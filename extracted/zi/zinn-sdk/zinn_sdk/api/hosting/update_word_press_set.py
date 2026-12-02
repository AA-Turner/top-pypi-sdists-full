from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.word_press_set import WordPressSet
from ...models.word_press_set_write import WordPressSetWrite
from ...types import Response


def _get_kwargs(
    set_id: UUID,
    *,
    body: WordPressSetWrite,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/wordpress/sets/{set_id}".format(
            set_id=quote(str(set_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | WordPressSet | None:
    if response.status_code == 200:
        response_200 = WordPressSet.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | WordPressSet]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    set_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: WordPressSetWrite,
) -> Response[Error | WordPressSet]:
    """Change a saved set. Only the fields sent change.

     Same validation as `createWordPressSet`. Another org's set is a `404`, never a `403`. Requires
    `sites.view` and `sites.panel_access`.

    Args:
        set_id (UUID):
        body (WordPressSetWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | WordPressSet]
    """

    kwargs = _get_kwargs(
        set_id=set_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    set_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: WordPressSetWrite,
) -> Error | WordPressSet | None:
    """Change a saved set. Only the fields sent change.

     Same validation as `createWordPressSet`. Another org's set is a `404`, never a `403`. Requires
    `sites.view` and `sites.panel_access`.

    Args:
        set_id (UUID):
        body (WordPressSetWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | WordPressSet
    """

    return sync_detailed(
        set_id=set_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    set_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: WordPressSetWrite,
) -> Response[Error | WordPressSet]:
    """Change a saved set. Only the fields sent change.

     Same validation as `createWordPressSet`. Another org's set is a `404`, never a `403`. Requires
    `sites.view` and `sites.panel_access`.

    Args:
        set_id (UUID):
        body (WordPressSetWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | WordPressSet]
    """

    kwargs = _get_kwargs(
        set_id=set_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    set_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: WordPressSetWrite,
) -> Error | WordPressSet | None:
    """Change a saved set. Only the fields sent change.

     Same validation as `createWordPressSet`. Another org's set is a `404`, never a `403`. Requires
    `sites.view` and `sites.panel_access`.

    Args:
        set_id (UUID):
        body (WordPressSetWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | WordPressSet
    """

    return (
        await asyncio_detailed(
            set_id=set_id,
            client=client,
            body=body,
        )
    ).parsed
