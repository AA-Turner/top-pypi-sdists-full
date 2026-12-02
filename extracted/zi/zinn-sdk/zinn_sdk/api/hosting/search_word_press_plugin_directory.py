from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.word_press_plugin_directory_page import WordPressPluginDirectoryPage
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    q: str,
    page: int | Unset = 1,
    per_page: int | Unset = 24,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["q"] = q

    params["page"] = page

    params["per_page"] = per_page

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/wordpress/plugin-directory",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | WordPressPluginDirectoryPage | None:
    if response.status_code == 200:
        response_200 = WordPressPluginDirectoryPage.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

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
) -> Response[Error | WordPressPluginDirectoryPage]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    q: str,
    page: int | Unset = 1,
    per_page: int | Unset = 24,
) -> Response[Error | WordPressPluginDirectoryPage]:
    """Search the WordPress plugin directory.

     Plugins a customer can install, from the wordpress.org directory. **Collection-level and not under a
    site**, because choosing a plugin comes before choosing where to put it — the fleet-wide manager
    picks the plugin first and the sites second, and hanging this off `/v1/sites/{siteId}/…` would force
    it to name an irrelevant site to search.

    An empty or whitespace-only `q` returns an empty page rather than the directory's popularity
    ranking: sixty thousand plugins nobody asked for, one upstream call per keystroke of nothing.

    `rating` is normalised to **0–5**. The upstream reports 0–100, and a client rendering that as stars
    without dividing shows every plugin as full marks. `author` is plain text — upstream sends it as an
    HTML anchor, which is stripped here so a vendor's markup never reaches our page.

    Requires `sites.view`. The upstream is unauthenticated and read-only; our egress routing for it is
    registered as `wordpress_org`.

    Args:
        q (str):  Example: security.
        page (int | Unset):  Default: 1.
        per_page (int | Unset):  Default: 24.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | WordPressPluginDirectoryPage]
    """

    kwargs = _get_kwargs(
        q=q,
        page=page,
        per_page=per_page,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    q: str,
    page: int | Unset = 1,
    per_page: int | Unset = 24,
) -> Error | WordPressPluginDirectoryPage | None:
    """Search the WordPress plugin directory.

     Plugins a customer can install, from the wordpress.org directory. **Collection-level and not under a
    site**, because choosing a plugin comes before choosing where to put it — the fleet-wide manager
    picks the plugin first and the sites second, and hanging this off `/v1/sites/{siteId}/…` would force
    it to name an irrelevant site to search.

    An empty or whitespace-only `q` returns an empty page rather than the directory's popularity
    ranking: sixty thousand plugins nobody asked for, one upstream call per keystroke of nothing.

    `rating` is normalised to **0–5**. The upstream reports 0–100, and a client rendering that as stars
    without dividing shows every plugin as full marks. `author` is plain text — upstream sends it as an
    HTML anchor, which is stripped here so a vendor's markup never reaches our page.

    Requires `sites.view`. The upstream is unauthenticated and read-only; our egress routing for it is
    registered as `wordpress_org`.

    Args:
        q (str):  Example: security.
        page (int | Unset):  Default: 1.
        per_page (int | Unset):  Default: 24.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | WordPressPluginDirectoryPage
    """

    return sync_detailed(
        client=client,
        q=q,
        page=page,
        per_page=per_page,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    q: str,
    page: int | Unset = 1,
    per_page: int | Unset = 24,
) -> Response[Error | WordPressPluginDirectoryPage]:
    """Search the WordPress plugin directory.

     Plugins a customer can install, from the wordpress.org directory. **Collection-level and not under a
    site**, because choosing a plugin comes before choosing where to put it — the fleet-wide manager
    picks the plugin first and the sites second, and hanging this off `/v1/sites/{siteId}/…` would force
    it to name an irrelevant site to search.

    An empty or whitespace-only `q` returns an empty page rather than the directory's popularity
    ranking: sixty thousand plugins nobody asked for, one upstream call per keystroke of nothing.

    `rating` is normalised to **0–5**. The upstream reports 0–100, and a client rendering that as stars
    without dividing shows every plugin as full marks. `author` is plain text — upstream sends it as an
    HTML anchor, which is stripped here so a vendor's markup never reaches our page.

    Requires `sites.view`. The upstream is unauthenticated and read-only; our egress routing for it is
    registered as `wordpress_org`.

    Args:
        q (str):  Example: security.
        page (int | Unset):  Default: 1.
        per_page (int | Unset):  Default: 24.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | WordPressPluginDirectoryPage]
    """

    kwargs = _get_kwargs(
        q=q,
        page=page,
        per_page=per_page,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    q: str,
    page: int | Unset = 1,
    per_page: int | Unset = 24,
) -> Error | WordPressPluginDirectoryPage | None:
    """Search the WordPress plugin directory.

     Plugins a customer can install, from the wordpress.org directory. **Collection-level and not under a
    site**, because choosing a plugin comes before choosing where to put it — the fleet-wide manager
    picks the plugin first and the sites second, and hanging this off `/v1/sites/{siteId}/…` would force
    it to name an irrelevant site to search.

    An empty or whitespace-only `q` returns an empty page rather than the directory's popularity
    ranking: sixty thousand plugins nobody asked for, one upstream call per keystroke of nothing.

    `rating` is normalised to **0–5**. The upstream reports 0–100, and a client rendering that as stars
    without dividing shows every plugin as full marks. `author` is plain text — upstream sends it as an
    HTML anchor, which is stripped here so a vendor's markup never reaches our page.

    Requires `sites.view`. The upstream is unauthenticated and read-only; our egress routing for it is
    registered as `wordpress_org`.

    Args:
        q (str):  Example: security.
        page (int | Unset):  Default: 1.
        per_page (int | Unset):  Default: 24.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | WordPressPluginDirectoryPage
    """

    return (
        await asyncio_detailed(
            client=client,
            q=q,
            page=page,
            per_page=per_page,
        )
    ).parsed
