from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.install_site_word_press_plugin_files_body import InstallSiteWordPressPluginFilesBody
from ...models.install_site_word_press_plugin_json_body import InstallSiteWordPressPluginJsonBody
from ...models.site_word_press_plugin_list import SiteWordPressPluginList
from ...types import UNSET, Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: InstallSiteWordPressPluginJsonBody | InstallSiteWordPressPluginFilesBody | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/wordpress/plugins".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    if isinstance(body, InstallSiteWordPressPluginJsonBody):
        _kwargs["json"] = body.to_dict()

        headers["Content-Type"] = "application/json"
    if isinstance(body, InstallSiteWordPressPluginFilesBody):
        _kwargs["files"] = body.to_multipart()

        headers["Content-Type"] = "multipart/form-data; boundary=+++"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteWordPressPluginList | None:
    if response.status_code == 200:
        response_200 = SiteWordPressPluginList.from_dict(response.json())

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

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

    if response.status_code == 413:
        response_413 = Error.from_dict(response.json())

        return response_413

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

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
) -> Response[Error | SiteWordPressPluginList]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: InstallSiteWordPressPluginJsonBody | InstallSiteWordPressPluginFilesBody | Unset = UNSET,
) -> Response[Error | SiteWordPressPluginList]:
    """Install a plugin on a site's WordPress.

     Installs a plugin and, by default, activates it. Either from the **wordpress.org directory** by
    `slug` (what `searchWordPressPluginDirectory` returns), or from a **zip the customer uploads**.

    ⛔ Exactly one of `slug` and `zip` — never both. A request carrying both is refused `422` rather than
    resolved by precedence, because a caller that sent the wrong one would otherwise install something
    it did not ask for and be told it succeeded.

    Idempotent: a plugin already present is activated rather than reinstalled, and an upload of a plugin
    that is already there replaces it in place. Nothing is ever removed — use
    `deleteSiteWordPressPlugin` for that.

    ⚠️ An uploaded zip is **the customer's own code running on their own site**, and we do not review
    it. It is size-capped at **256 MB** — send it as `multipart/form-data` (`file`); the base64 `zip`
    field is bounded by the 32 MB JSON body cap — and rejected unless it is a valid archive containing a
    single top-level directory with a PHP plugin header, which is what WordPress itself requires — not a
    security review, and not presented as one.

    Refused `422` when the package type does not carry `wp_plugins`, or when WordPress is not installed.
    `404` for a site with no vendor hosting package. Requires `sites.view` and `sites.panel_access`.

    **A slug wordpress.org does not list (P3-086).** When a `slug` install fails and the directory
    answers that it has no such plugin, the `422` carries the refusal key
    `refusal.wordpress.pluginNotInDirectory` (params `slug`) instead of the generic "try again" failure.
    A directory that cannot be reached leaves the original failure.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (InstallSiteWordPressPluginJsonBody):
        body (InstallSiteWordPressPluginFilesBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteWordPressPluginList]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: InstallSiteWordPressPluginJsonBody | InstallSiteWordPressPluginFilesBody | Unset = UNSET,
) -> Error | SiteWordPressPluginList | None:
    """Install a plugin on a site's WordPress.

     Installs a plugin and, by default, activates it. Either from the **wordpress.org directory** by
    `slug` (what `searchWordPressPluginDirectory` returns), or from a **zip the customer uploads**.

    ⛔ Exactly one of `slug` and `zip` — never both. A request carrying both is refused `422` rather than
    resolved by precedence, because a caller that sent the wrong one would otherwise install something
    it did not ask for and be told it succeeded.

    Idempotent: a plugin already present is activated rather than reinstalled, and an upload of a plugin
    that is already there replaces it in place. Nothing is ever removed — use
    `deleteSiteWordPressPlugin` for that.

    ⚠️ An uploaded zip is **the customer's own code running on their own site**, and we do not review
    it. It is size-capped at **256 MB** — send it as `multipart/form-data` (`file`); the base64 `zip`
    field is bounded by the 32 MB JSON body cap — and rejected unless it is a valid archive containing a
    single top-level directory with a PHP plugin header, which is what WordPress itself requires — not a
    security review, and not presented as one.

    Refused `422` when the package type does not carry `wp_plugins`, or when WordPress is not installed.
    `404` for a site with no vendor hosting package. Requires `sites.view` and `sites.panel_access`.

    **A slug wordpress.org does not list (P3-086).** When a `slug` install fails and the directory
    answers that it has no such plugin, the `422` carries the refusal key
    `refusal.wordpress.pluginNotInDirectory` (params `slug`) instead of the generic "try again" failure.
    A directory that cannot be reached leaves the original failure.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (InstallSiteWordPressPluginJsonBody):
        body (InstallSiteWordPressPluginFilesBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteWordPressPluginList
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: InstallSiteWordPressPluginJsonBody | InstallSiteWordPressPluginFilesBody | Unset = UNSET,
) -> Response[Error | SiteWordPressPluginList]:
    """Install a plugin on a site's WordPress.

     Installs a plugin and, by default, activates it. Either from the **wordpress.org directory** by
    `slug` (what `searchWordPressPluginDirectory` returns), or from a **zip the customer uploads**.

    ⛔ Exactly one of `slug` and `zip` — never both. A request carrying both is refused `422` rather than
    resolved by precedence, because a caller that sent the wrong one would otherwise install something
    it did not ask for and be told it succeeded.

    Idempotent: a plugin already present is activated rather than reinstalled, and an upload of a plugin
    that is already there replaces it in place. Nothing is ever removed — use
    `deleteSiteWordPressPlugin` for that.

    ⚠️ An uploaded zip is **the customer's own code running on their own site**, and we do not review
    it. It is size-capped at **256 MB** — send it as `multipart/form-data` (`file`); the base64 `zip`
    field is bounded by the 32 MB JSON body cap — and rejected unless it is a valid archive containing a
    single top-level directory with a PHP plugin header, which is what WordPress itself requires — not a
    security review, and not presented as one.

    Refused `422` when the package type does not carry `wp_plugins`, or when WordPress is not installed.
    `404` for a site with no vendor hosting package. Requires `sites.view` and `sites.panel_access`.

    **A slug wordpress.org does not list (P3-086).** When a `slug` install fails and the directory
    answers that it has no such plugin, the `422` carries the refusal key
    `refusal.wordpress.pluginNotInDirectory` (params `slug`) instead of the generic "try again" failure.
    A directory that cannot be reached leaves the original failure.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (InstallSiteWordPressPluginJsonBody):
        body (InstallSiteWordPressPluginFilesBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteWordPressPluginList]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: InstallSiteWordPressPluginJsonBody | InstallSiteWordPressPluginFilesBody | Unset = UNSET,
) -> Error | SiteWordPressPluginList | None:
    """Install a plugin on a site's WordPress.

     Installs a plugin and, by default, activates it. Either from the **wordpress.org directory** by
    `slug` (what `searchWordPressPluginDirectory` returns), or from a **zip the customer uploads**.

    ⛔ Exactly one of `slug` and `zip` — never both. A request carrying both is refused `422` rather than
    resolved by precedence, because a caller that sent the wrong one would otherwise install something
    it did not ask for and be told it succeeded.

    Idempotent: a plugin already present is activated rather than reinstalled, and an upload of a plugin
    that is already there replaces it in place. Nothing is ever removed — use
    `deleteSiteWordPressPlugin` for that.

    ⚠️ An uploaded zip is **the customer's own code running on their own site**, and we do not review
    it. It is size-capped at **256 MB** — send it as `multipart/form-data` (`file`); the base64 `zip`
    field is bounded by the 32 MB JSON body cap — and rejected unless it is a valid archive containing a
    single top-level directory with a PHP plugin header, which is what WordPress itself requires — not a
    security review, and not presented as one.

    Refused `422` when the package type does not carry `wp_plugins`, or when WordPress is not installed.
    `404` for a site with no vendor hosting package. Requires `sites.view` and `sites.panel_access`.

    **A slug wordpress.org does not list (P3-086).** When a `slug` install fails and the directory
    answers that it has no such plugin, the `422` carries the refusal key
    `refusal.wordpress.pluginNotInDirectory` (params `slug`) instead of the generic "try again" failure.
    A directory that cannot be reached leaves the original failure.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (InstallSiteWordPressPluginJsonBody):
        body (InstallSiteWordPressPluginFilesBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteWordPressPluginList
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
