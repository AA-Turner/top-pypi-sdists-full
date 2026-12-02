from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.word_press_theme_directory_page import WordPressThemeDirectoryPage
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
        "url": "/v1/wordpress/theme-directory",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | WordPressThemeDirectoryPage | None:
    if response.status_code == 200:
        response_200 = WordPressThemeDirectoryPage.from_dict(response.json())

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
) -> Response[Error | WordPressThemeDirectoryPage]:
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
) -> Response[Error | WordPressThemeDirectoryPage]:
    """Search the WordPress theme directory.

     Themes a customer can install, from the wordpress.org directory. **Collection-level and not under a
    site**, for the same reason as the plugin catalogue: choosing a theme comes before choosing where to
    put it.

    An empty or whitespace-only `q` returns an empty page rather than the directory's popularity
    ranking.

    `rating` is normalised to **0–5** (upstream reports 0–100). `author` is plain text — upstream
    returns it as an **object** on this API and as an HTML anchor on the plugin one, so neither shape
    reaches our page. `screenshot_url` and `preview_url` are normalised to `https`: upstream emits them
    protocol-relative (`//ts.w.org/…`), which is a working URL in a browser and a broken one everywhere
    else.

    ⚠️ `screenshot_url` and `preview_url` are **third-party URLs** a client will put in an `<img src>`
    and an anchor. Choosing a theme without seeing it is not a feature, so they travel; this is a
    considered risk, not an oversight. The engine never fetches them.

    Requires `sites.view`. Our egress routing for the upstream is registered as `wordpress_org` — the
    **same** service key as the plugin directory, because it is the same host, the same (absent) account
    and therefore the same throttling subject.

    Args:
        q (str):  Example: portfolio.
        page (int | Unset):  Default: 1.
        per_page (int | Unset):  Default: 24.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | WordPressThemeDirectoryPage]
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
) -> Error | WordPressThemeDirectoryPage | None:
    """Search the WordPress theme directory.

     Themes a customer can install, from the wordpress.org directory. **Collection-level and not under a
    site**, for the same reason as the plugin catalogue: choosing a theme comes before choosing where to
    put it.

    An empty or whitespace-only `q` returns an empty page rather than the directory's popularity
    ranking.

    `rating` is normalised to **0–5** (upstream reports 0–100). `author` is plain text — upstream
    returns it as an **object** on this API and as an HTML anchor on the plugin one, so neither shape
    reaches our page. `screenshot_url` and `preview_url` are normalised to `https`: upstream emits them
    protocol-relative (`//ts.w.org/…`), which is a working URL in a browser and a broken one everywhere
    else.

    ⚠️ `screenshot_url` and `preview_url` are **third-party URLs** a client will put in an `<img src>`
    and an anchor. Choosing a theme without seeing it is not a feature, so they travel; this is a
    considered risk, not an oversight. The engine never fetches them.

    Requires `sites.view`. Our egress routing for the upstream is registered as `wordpress_org` — the
    **same** service key as the plugin directory, because it is the same host, the same (absent) account
    and therefore the same throttling subject.

    Args:
        q (str):  Example: portfolio.
        page (int | Unset):  Default: 1.
        per_page (int | Unset):  Default: 24.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | WordPressThemeDirectoryPage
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
) -> Response[Error | WordPressThemeDirectoryPage]:
    """Search the WordPress theme directory.

     Themes a customer can install, from the wordpress.org directory. **Collection-level and not under a
    site**, for the same reason as the plugin catalogue: choosing a theme comes before choosing where to
    put it.

    An empty or whitespace-only `q` returns an empty page rather than the directory's popularity
    ranking.

    `rating` is normalised to **0–5** (upstream reports 0–100). `author` is plain text — upstream
    returns it as an **object** on this API and as an HTML anchor on the plugin one, so neither shape
    reaches our page. `screenshot_url` and `preview_url` are normalised to `https`: upstream emits them
    protocol-relative (`//ts.w.org/…`), which is a working URL in a browser and a broken one everywhere
    else.

    ⚠️ `screenshot_url` and `preview_url` are **third-party URLs** a client will put in an `<img src>`
    and an anchor. Choosing a theme without seeing it is not a feature, so they travel; this is a
    considered risk, not an oversight. The engine never fetches them.

    Requires `sites.view`. Our egress routing for the upstream is registered as `wordpress_org` — the
    **same** service key as the plugin directory, because it is the same host, the same (absent) account
    and therefore the same throttling subject.

    Args:
        q (str):  Example: portfolio.
        page (int | Unset):  Default: 1.
        per_page (int | Unset):  Default: 24.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | WordPressThemeDirectoryPage]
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
) -> Error | WordPressThemeDirectoryPage | None:
    """Search the WordPress theme directory.

     Themes a customer can install, from the wordpress.org directory. **Collection-level and not under a
    site**, for the same reason as the plugin catalogue: choosing a theme comes before choosing where to
    put it.

    An empty or whitespace-only `q` returns an empty page rather than the directory's popularity
    ranking.

    `rating` is normalised to **0–5** (upstream reports 0–100). `author` is plain text — upstream
    returns it as an **object** on this API and as an HTML anchor on the plugin one, so neither shape
    reaches our page. `screenshot_url` and `preview_url` are normalised to `https`: upstream emits them
    protocol-relative (`//ts.w.org/…`), which is a working URL in a browser and a broken one everywhere
    else.

    ⚠️ `screenshot_url` and `preview_url` are **third-party URLs** a client will put in an `<img src>`
    and an anchor. Choosing a theme without seeing it is not a feature, so they travel; this is a
    considered risk, not an oversight. The engine never fetches them.

    Requires `sites.view`. Our egress routing for the upstream is registered as `wordpress_org` — the
    **same** service key as the plugin directory, because it is the same host, the same (absent) account
    and therefore the same throttling subject.

    Args:
        q (str):  Example: portfolio.
        page (int | Unset):  Default: 1.
        per_page (int | Unset):  Default: 24.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | WordPressThemeDirectoryPage
    """

    return (
        await asyncio_detailed(
            client=client,
            q=q,
            page=page,
            per_page=per_page,
        )
    ).parsed
