from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.run_site_word_press_search_replace_body import RunSiteWordPressSearchReplaceBody
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: RunSiteWordPressSearchReplaceBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/wordpress/search-replace".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Any | Error | None:
    if response.status_code == 202:
        response_202 = cast(Any, None)
        return response_202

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Any | Error]:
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
    body: RunSiteWordPressSearchReplaceBody,
) -> Response[Any | Error]:
    """Rewrite a string throughout a site's WordPress database.

     P3-078: on a WordPress multisite network search and replace is refused with `422` and the refusal
    key `refusal.wordpress.multisiteUnsafe`, because it would leave the sub-sites pointing at the wrong
    address; nothing is changed.
    ⛔ **Destructive and irreversible from this platform.** It rewrites every occurrence in the site's
    database, including inside serialised values, and this platform holds no copy of what was there
    before. the platform returns no body, so a refusal cannot be detected after the fact — every
    protection is in **front** of the call: the package must carry `wp_search_replace`, WordPress must
    be installed, and `search` must not be blank (an empty search rewrites every row in the database,
    and it is refused twice — at the field and again before the vendor call).

    The client is required to take a typed confirmation naming the site.

    **Asynchronous.** Only the cheap refusals (capability, WordPress installed, blank search) run in the
    request; the safety backup and the rewrite run in the `SiteWordPressSearchReplaceWorkflow` (one per
    site, `hosting-provisioning` queue). In the request, a real site's backup outlived the request
    budget (BACKUPACCUM1114-SR). The two terms are held in a short-lived tenant-scoped row, never in
    workflow history (`search` can be a secret), and deleted when the rewrite ends. The
    `wordpress.search-replace` activity row (the search LENGTH only, never either term) is written when
    the rewrite HAS happened, `wordpress.search_replace_failed` (with a redacted reason) when it did
    not.

    `202` and no body. `404` for a site with no vendor hosting package. `409`
    (`refusal.hosting.wordpressSearchReplaceInFlight`) while a rewrite of this site is already running.
    `503` (`refusal.hosting.wordpressSearchReplaceUnavailable`) when the workflow engine cannot be
    reached; nothing was started and nothing was stored. The workflow starts once the request has
    committed; a start that fails after that writes `wordpress.search_replace_failed` (`reason`
    `in_flight` or `unavailable`) and deletes the terms. Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (RunSiteWordPressSearchReplaceBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error]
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
    body: RunSiteWordPressSearchReplaceBody,
) -> Any | Error | None:
    """Rewrite a string throughout a site's WordPress database.

     P3-078: on a WordPress multisite network search and replace is refused with `422` and the refusal
    key `refusal.wordpress.multisiteUnsafe`, because it would leave the sub-sites pointing at the wrong
    address; nothing is changed.
    ⛔ **Destructive and irreversible from this platform.** It rewrites every occurrence in the site's
    database, including inside serialised values, and this platform holds no copy of what was there
    before. the platform returns no body, so a refusal cannot be detected after the fact — every
    protection is in **front** of the call: the package must carry `wp_search_replace`, WordPress must
    be installed, and `search` must not be blank (an empty search rewrites every row in the database,
    and it is refused twice — at the field and again before the vendor call).

    The client is required to take a typed confirmation naming the site.

    **Asynchronous.** Only the cheap refusals (capability, WordPress installed, blank search) run in the
    request; the safety backup and the rewrite run in the `SiteWordPressSearchReplaceWorkflow` (one per
    site, `hosting-provisioning` queue). In the request, a real site's backup outlived the request
    budget (BACKUPACCUM1114-SR). The two terms are held in a short-lived tenant-scoped row, never in
    workflow history (`search` can be a secret), and deleted when the rewrite ends. The
    `wordpress.search-replace` activity row (the search LENGTH only, never either term) is written when
    the rewrite HAS happened, `wordpress.search_replace_failed` (with a redacted reason) when it did
    not.

    `202` and no body. `404` for a site with no vendor hosting package. `409`
    (`refusal.hosting.wordpressSearchReplaceInFlight`) while a rewrite of this site is already running.
    `503` (`refusal.hosting.wordpressSearchReplaceUnavailable`) when the workflow engine cannot be
    reached; nothing was started and nothing was stored. The workflow starts once the request has
    committed; a start that fails after that writes `wordpress.search_replace_failed` (`reason`
    `in_flight` or `unavailable`) and deletes the terms. Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (RunSiteWordPressSearchReplaceBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error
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
    body: RunSiteWordPressSearchReplaceBody,
) -> Response[Any | Error]:
    """Rewrite a string throughout a site's WordPress database.

     P3-078: on a WordPress multisite network search and replace is refused with `422` and the refusal
    key `refusal.wordpress.multisiteUnsafe`, because it would leave the sub-sites pointing at the wrong
    address; nothing is changed.
    ⛔ **Destructive and irreversible from this platform.** It rewrites every occurrence in the site's
    database, including inside serialised values, and this platform holds no copy of what was there
    before. the platform returns no body, so a refusal cannot be detected after the fact — every
    protection is in **front** of the call: the package must carry `wp_search_replace`, WordPress must
    be installed, and `search` must not be blank (an empty search rewrites every row in the database,
    and it is refused twice — at the field and again before the vendor call).

    The client is required to take a typed confirmation naming the site.

    **Asynchronous.** Only the cheap refusals (capability, WordPress installed, blank search) run in the
    request; the safety backup and the rewrite run in the `SiteWordPressSearchReplaceWorkflow` (one per
    site, `hosting-provisioning` queue). In the request, a real site's backup outlived the request
    budget (BACKUPACCUM1114-SR). The two terms are held in a short-lived tenant-scoped row, never in
    workflow history (`search` can be a secret), and deleted when the rewrite ends. The
    `wordpress.search-replace` activity row (the search LENGTH only, never either term) is written when
    the rewrite HAS happened, `wordpress.search_replace_failed` (with a redacted reason) when it did
    not.

    `202` and no body. `404` for a site with no vendor hosting package. `409`
    (`refusal.hosting.wordpressSearchReplaceInFlight`) while a rewrite of this site is already running.
    `503` (`refusal.hosting.wordpressSearchReplaceUnavailable`) when the workflow engine cannot be
    reached; nothing was started and nothing was stored. The workflow starts once the request has
    committed; a start that fails after that writes `wordpress.search_replace_failed` (`reason`
    `in_flight` or `unavailable`) and deletes the terms. Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (RunSiteWordPressSearchReplaceBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error]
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
    body: RunSiteWordPressSearchReplaceBody,
) -> Any | Error | None:
    """Rewrite a string throughout a site's WordPress database.

     P3-078: on a WordPress multisite network search and replace is refused with `422` and the refusal
    key `refusal.wordpress.multisiteUnsafe`, because it would leave the sub-sites pointing at the wrong
    address; nothing is changed.
    ⛔ **Destructive and irreversible from this platform.** It rewrites every occurrence in the site's
    database, including inside serialised values, and this platform holds no copy of what was there
    before. the platform returns no body, so a refusal cannot be detected after the fact — every
    protection is in **front** of the call: the package must carry `wp_search_replace`, WordPress must
    be installed, and `search` must not be blank (an empty search rewrites every row in the database,
    and it is refused twice — at the field and again before the vendor call).

    The client is required to take a typed confirmation naming the site.

    **Asynchronous.** Only the cheap refusals (capability, WordPress installed, blank search) run in the
    request; the safety backup and the rewrite run in the `SiteWordPressSearchReplaceWorkflow` (one per
    site, `hosting-provisioning` queue). In the request, a real site's backup outlived the request
    budget (BACKUPACCUM1114-SR). The two terms are held in a short-lived tenant-scoped row, never in
    workflow history (`search` can be a secret), and deleted when the rewrite ends. The
    `wordpress.search-replace` activity row (the search LENGTH only, never either term) is written when
    the rewrite HAS happened, `wordpress.search_replace_failed` (with a redacted reason) when it did
    not.

    `202` and no body. `404` for a site with no vendor hosting package. `409`
    (`refusal.hosting.wordpressSearchReplaceInFlight`) while a rewrite of this site is already running.
    `503` (`refusal.hosting.wordpressSearchReplaceUnavailable`) when the workflow engine cannot be
    reached; nothing was started and nothing was stored. The workflow starts once the request has
    committed; a start that fails after that writes `wordpress.search_replace_failed` (`reason`
    `in_flight` or `unavailable`) and deletes the terms. Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (RunSiteWordPressSearchReplaceBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
