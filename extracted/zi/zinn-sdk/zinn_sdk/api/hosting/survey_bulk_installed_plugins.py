from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.bulk_installed_plugins import BulkInstalledPlugins
from ...models.bulk_installed_plugins_request import BulkInstalledPluginsRequest
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    *,
    body: BulkInstalledPluginsRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/bulk-jobs/installed-plugins",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> BulkInstalledPlugins | Error | None:
    if response.status_code == 200:
        response_200 = BulkInstalledPlugins.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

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
) -> Response[BulkInstalledPlugins | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: BulkInstalledPluginsRequest,
) -> Response[BulkInstalledPlugins | Error]:
    """What is already installed across a bulk selection.

     The candidate list for `plugin_activate`, `plugin_deactivate`, `plugin_remove` and `plugin_update`
    and `theme_update` (themes, P3-159) — read from the **sites themselves**, not from the wordpress.org
    directory. Installing picks from what could go on; activating picks from what is already there, and
    those are different questions.

    **POST, and it writes nothing.** Same reason as `previewBulkJob` beside it: an explicit selection of
    400 site ids does not survive a query string that proxies, browsers and access logs will truncate or
    record. No row is written and no job is started.

    ⛔ **This is one network call per site, so it reads a bounded SAMPLE and says so.** `matched` counts
    the whole selection, `eligible` counts the ones that could take the operation, and `read` counts the
    ones actually listed — three separate numbers, because a blind version of this endpoint would return
    `read: 0`, which must never be readable as *"nothing is installed"*. Sites that could not be reached
    are named in `unreadable` rather than dropped into a shorter list that looks complete.

    `uniform` is `false` when the read sites do not all carry the same plugins, so the screen can say
    that plainly instead of silently acting on a subset.

    Must-use plugins and drop-ins (WP-CLI status `must-use` / `dropin`) are never in the list: WordPress
    loads them itself, so a bulk activate, deactivate, update or removal of one can only fail (P3-072).

    Requires `sites.view` plus the operation's own key — never a cheaper door than the single-site
    listing.

    Args:
        body (BulkInstalledPluginsRequest): Which sites to read. The selector fields are the same
            three `previewBulkJob` takes, so the survey and the job that follows it resolve the
            identical set.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BulkInstalledPlugins | Error]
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
    client: AuthenticatedClient | Client,
    body: BulkInstalledPluginsRequest,
) -> BulkInstalledPlugins | Error | None:
    """What is already installed across a bulk selection.

     The candidate list for `plugin_activate`, `plugin_deactivate`, `plugin_remove` and `plugin_update`
    and `theme_update` (themes, P3-159) — read from the **sites themselves**, not from the wordpress.org
    directory. Installing picks from what could go on; activating picks from what is already there, and
    those are different questions.

    **POST, and it writes nothing.** Same reason as `previewBulkJob` beside it: an explicit selection of
    400 site ids does not survive a query string that proxies, browsers and access logs will truncate or
    record. No row is written and no job is started.

    ⛔ **This is one network call per site, so it reads a bounded SAMPLE and says so.** `matched` counts
    the whole selection, `eligible` counts the ones that could take the operation, and `read` counts the
    ones actually listed — three separate numbers, because a blind version of this endpoint would return
    `read: 0`, which must never be readable as *"nothing is installed"*. Sites that could not be reached
    are named in `unreadable` rather than dropped into a shorter list that looks complete.

    `uniform` is `false` when the read sites do not all carry the same plugins, so the screen can say
    that plainly instead of silently acting on a subset.

    Must-use plugins and drop-ins (WP-CLI status `must-use` / `dropin`) are never in the list: WordPress
    loads them itself, so a bulk activate, deactivate, update or removal of one can only fail (P3-072).

    Requires `sites.view` plus the operation's own key — never a cheaper door than the single-site
    listing.

    Args:
        body (BulkInstalledPluginsRequest): Which sites to read. The selector fields are the same
            three `previewBulkJob` takes, so the survey and the job that follows it resolve the
            identical set.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BulkInstalledPlugins | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: BulkInstalledPluginsRequest,
) -> Response[BulkInstalledPlugins | Error]:
    """What is already installed across a bulk selection.

     The candidate list for `plugin_activate`, `plugin_deactivate`, `plugin_remove` and `plugin_update`
    and `theme_update` (themes, P3-159) — read from the **sites themselves**, not from the wordpress.org
    directory. Installing picks from what could go on; activating picks from what is already there, and
    those are different questions.

    **POST, and it writes nothing.** Same reason as `previewBulkJob` beside it: an explicit selection of
    400 site ids does not survive a query string that proxies, browsers and access logs will truncate or
    record. No row is written and no job is started.

    ⛔ **This is one network call per site, so it reads a bounded SAMPLE and says so.** `matched` counts
    the whole selection, `eligible` counts the ones that could take the operation, and `read` counts the
    ones actually listed — three separate numbers, because a blind version of this endpoint would return
    `read: 0`, which must never be readable as *"nothing is installed"*. Sites that could not be reached
    are named in `unreadable` rather than dropped into a shorter list that looks complete.

    `uniform` is `false` when the read sites do not all carry the same plugins, so the screen can say
    that plainly instead of silently acting on a subset.

    Must-use plugins and drop-ins (WP-CLI status `must-use` / `dropin`) are never in the list: WordPress
    loads them itself, so a bulk activate, deactivate, update or removal of one can only fail (P3-072).

    Requires `sites.view` plus the operation's own key — never a cheaper door than the single-site
    listing.

    Args:
        body (BulkInstalledPluginsRequest): Which sites to read. The selector fields are the same
            three `previewBulkJob` takes, so the survey and the job that follows it resolve the
            identical set.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BulkInstalledPlugins | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: BulkInstalledPluginsRequest,
) -> BulkInstalledPlugins | Error | None:
    """What is already installed across a bulk selection.

     The candidate list for `plugin_activate`, `plugin_deactivate`, `plugin_remove` and `plugin_update`
    and `theme_update` (themes, P3-159) — read from the **sites themselves**, not from the wordpress.org
    directory. Installing picks from what could go on; activating picks from what is already there, and
    those are different questions.

    **POST, and it writes nothing.** Same reason as `previewBulkJob` beside it: an explicit selection of
    400 site ids does not survive a query string that proxies, browsers and access logs will truncate or
    record. No row is written and no job is started.

    ⛔ **This is one network call per site, so it reads a bounded SAMPLE and says so.** `matched` counts
    the whole selection, `eligible` counts the ones that could take the operation, and `read` counts the
    ones actually listed — three separate numbers, because a blind version of this endpoint would return
    `read: 0`, which must never be readable as *"nothing is installed"*. Sites that could not be reached
    are named in `unreadable` rather than dropped into a shorter list that looks complete.

    `uniform` is `false` when the read sites do not all carry the same plugins, so the screen can say
    that plainly instead of silently acting on a subset.

    Must-use plugins and drop-ins (WP-CLI status `must-use` / `dropin`) are never in the list: WordPress
    loads them itself, so a bulk activate, deactivate, update or removal of one can only fail (P3-072).

    Requires `sites.view` plus the operation's own key — never a cheaper door than the single-site
    listing.

    Args:
        body (BulkInstalledPluginsRequest): Which sites to read. The selector fields are the same
            three `previewBulkJob` takes, so the survey and the job that follows it resolve the
            identical set.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BulkInstalledPlugins | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
