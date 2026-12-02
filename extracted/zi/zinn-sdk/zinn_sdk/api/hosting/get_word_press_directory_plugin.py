from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.word_press_directory_plugin import WordPressDirectoryPlugin
from ...types import Response


def _get_kwargs(
    slug: str,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/wordpress/plugin-directory/{slug}".format(
            slug=quote(str(slug), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | WordPressDirectoryPlugin | None:
    if response.status_code == 200:
        response_200 = WordPressDirectoryPlugin.from_dict(response.json())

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
) -> Response[Error | WordPressDirectoryPlugin]:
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
) -> Response[Error | WordPressDirectoryPlugin]:
    """One plugin from the WordPress directory.

     A single plugin, with its long-form `sections` (description, installation notes, changelog, FAQ)
    which the search deliberately omits — they are tens of kilobytes per plugin and no list view renders
    them.

    ⛔ A slug the directory does not know is a **`404`**. The upstream answers `200` with an `error`
    field for an unknown slug, which a naive client would render as a real plugin whose every field is
    empty — one the customer could click Install on.

    Requires `sites.view`.

    Args:
        slug (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | WordPressDirectoryPlugin]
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
) -> Error | WordPressDirectoryPlugin | None:
    """One plugin from the WordPress directory.

     A single plugin, with its long-form `sections` (description, installation notes, changelog, FAQ)
    which the search deliberately omits — they are tens of kilobytes per plugin and no list view renders
    them.

    ⛔ A slug the directory does not know is a **`404`**. The upstream answers `200` with an `error`
    field for an unknown slug, which a naive client would render as a real plugin whose every field is
    empty — one the customer could click Install on.

    Requires `sites.view`.

    Args:
        slug (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | WordPressDirectoryPlugin
    """

    return sync_detailed(
        slug=slug,
        client=client,
    ).parsed


async def asyncio_detailed(
    slug: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | WordPressDirectoryPlugin]:
    """One plugin from the WordPress directory.

     A single plugin, with its long-form `sections` (description, installation notes, changelog, FAQ)
    which the search deliberately omits — they are tens of kilobytes per plugin and no list view renders
    them.

    ⛔ A slug the directory does not know is a **`404`**. The upstream answers `200` with an `error`
    field for an unknown slug, which a naive client would render as a real plugin whose every field is
    empty — one the customer could click Install on.

    Requires `sites.view`.

    Args:
        slug (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | WordPressDirectoryPlugin]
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
) -> Error | WordPressDirectoryPlugin | None:
    """One plugin from the WordPress directory.

     A single plugin, with its long-form `sections` (description, installation notes, changelog, FAQ)
    which the search deliberately omits — they are tens of kilobytes per plugin and no list view renders
    them.

    ⛔ A slug the directory does not know is a **`404`**. The upstream answers `200` with an `error`
    field for an unknown slug, which a naive client would render as a real plugin whose every field is
    empty — one the customer could click Install on.

    Requires `sites.view`.

    Args:
        slug (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | WordPressDirectoryPlugin
    """

    return (
        await asyncio_detailed(
            slug=slug,
            client=client,
        )
    ).parsed
