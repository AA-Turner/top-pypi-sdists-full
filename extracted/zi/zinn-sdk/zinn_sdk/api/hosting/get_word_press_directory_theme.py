from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.word_press_directory_theme import WordPressDirectoryTheme
from ...types import Response


def _get_kwargs(
    slug: str,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/wordpress/theme-directory/{slug}".format(
            slug=quote(str(slug), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | WordPressDirectoryTheme | None:
    if response.status_code == 200:
        response_200 = WordPressDirectoryTheme.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | WordPressDirectoryTheme]:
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
) -> Response[Error | WordPressDirectoryTheme]:
    """One theme from the WordPress directory.

     ⛔ A slug the directory does not know is a **`404`**. The upstream answers `404` with an `error`
    field for an unknown slug — and, for some shapes, `200` with the same field — and both are turned
    into a real 404 here. Passing the payload through would render as a theme whose every field is
    empty, with an Install button on it.

    Requires `sites.view`.

    Args:
        slug (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | WordPressDirectoryTheme]
    """

    kwargs = _get_kwargs(
        slug=slug,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    slug: str,
    *,
    client: AuthenticatedClient | Client,
) -> Error | WordPressDirectoryTheme | None:
    """One theme from the WordPress directory.

     ⛔ A slug the directory does not know is a **`404`**. The upstream answers `404` with an `error`
    field for an unknown slug — and, for some shapes, `200` with the same field — and both are turned
    into a real 404 here. Passing the payload through would render as a theme whose every field is
    empty, with an Install button on it.

    Requires `sites.view`.

    Args:
        slug (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | WordPressDirectoryTheme
    """

    return sync_detailed(
        slug=slug,
        client=client,
    ).parsed


async def asyncio_detailed(
    slug: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | WordPressDirectoryTheme]:
    """One theme from the WordPress directory.

     ⛔ A slug the directory does not know is a **`404`**. The upstream answers `404` with an `error`
    field for an unknown slug — and, for some shapes, `200` with the same field — and both are turned
    into a real 404 here. Passing the payload through would render as a theme whose every field is
    empty, with an Install button on it.

    Requires `sites.view`.

    Args:
        slug (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | WordPressDirectoryTheme]
    """

    kwargs = _get_kwargs(
        slug=slug,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    slug: str,
    *,
    client: AuthenticatedClient | Client,
) -> Error | WordPressDirectoryTheme | None:
    """One theme from the WordPress directory.

     ⛔ A slug the directory does not know is a **`404`**. The upstream answers `404` with an `error`
    field for an unknown slug — and, for some shapes, `200` with the same field — and both are turned
    into a real 404 here. Passing the payload through would render as a theme whose every field is
    empty, with an Install button on it.

    Requires `sites.view`.

    Args:
        slug (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | WordPressDirectoryTheme
    """

    return (
        await asyncio_detailed(
            slug=slug,
            client=client,
        )
    ).parsed
