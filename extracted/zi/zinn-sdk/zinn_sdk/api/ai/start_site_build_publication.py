from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_maker_publication_envelope import SiteMakerPublicationEnvelope
from ...models.site_maker_publish_request import SiteMakerPublishRequest
from ...types import Response


def _get_kwargs(
    site_build_id: UUID,
    *,
    body: SiteMakerPublishRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ai/site-builds/{site_build_id}/publications".format(
            site_build_id=quote(str(site_build_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteMakerPublicationEnvelope | None:
    if response.status_code == 202:
        response_202 = SiteMakerPublicationEnvelope.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SiteMakerPublicationEnvelope]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    site_build_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SiteMakerPublishRequest,
) -> Response[Error | SiteMakerPublicationEnvelope]:
    """Publish a draft to a destination, taking a backup first when it destroys.

     Starts a durable publication and returns **202**, not 201: the work has been accepted and is
    running. A 201 would say the site is published when the backup has not started, and a customer reads
    "created" as "done".

    A destination `listSiteBuildTargets` marks `publishable: false` (no repository on a WordPress or PHP
    fleet site, or a static site still being set up) is refused with `not_publishable` before any row or
    backup is created (s1014 L57).

    `disposition` decides what happens to whatever is already on the destination:

    * `add_to` — every existing file is kept byte-for-byte and only new paths are written. A collision
    is **renamed** (`about.html` becomes `about-new.html`), never merged and never overwritten.
    * `revamp` — markup, stylesheets and scripts are replaced; content, data files and `robots.txt`,
    `sitemap.xml`, `.htaccess` and `ads.txt` are kept. A file type we have never seen defaults to kept.
    * `replace` — the whole tree becomes the draft. **Destructive.**
    * `wordpress` — a WordPress or WooCommerce site on our own hosting only, and its default: the draft
    is built inside WordPress as a block theme plus one real page per built page, with the home page as
    the front page. Idempotent (a retry updates the same pages), never deletes a post, page, plugin or
    theme, needs no typed confirmation, and takes a full backup first. Undo is restoring that backup.

    A `replace` requires `confirm_hostname` to equal the site's own primary domain, typed. A boolean
    flag would be satisfied by any client that set it — including a retry and every future caller that
    copied the previous request body — so it would confirm that a field exists rather than that a human
    read the domain.

    Anything that would overwrite live files takes a **full backup first** and waits for it to finish.
    That includes a `revamp` that happens to overwrite real pages: the requirement is keyed on what the
    publication does, not on which word was chosen. A site whose hosting cannot produce a backup is
    refused rather than published, because we cannot make the change reversible there.

    One live publication per destination at a time; a second is refused with `409`.

    Requires `hosting.deploy.manage`, and the target site is scoped by that same authority.

    Args:
        site_build_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteMakerPublishRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteMakerPublicationEnvelope]
    """

    kwargs = _get_kwargs(
        site_build_id=site_build_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_build_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SiteMakerPublishRequest,
) -> Error | SiteMakerPublicationEnvelope | None:
    """Publish a draft to a destination, taking a backup first when it destroys.

     Starts a durable publication and returns **202**, not 201: the work has been accepted and is
    running. A 201 would say the site is published when the backup has not started, and a customer reads
    "created" as "done".

    A destination `listSiteBuildTargets` marks `publishable: false` (no repository on a WordPress or PHP
    fleet site, or a static site still being set up) is refused with `not_publishable` before any row or
    backup is created (s1014 L57).

    `disposition` decides what happens to whatever is already on the destination:

    * `add_to` — every existing file is kept byte-for-byte and only new paths are written. A collision
    is **renamed** (`about.html` becomes `about-new.html`), never merged and never overwritten.
    * `revamp` — markup, stylesheets and scripts are replaced; content, data files and `robots.txt`,
    `sitemap.xml`, `.htaccess` and `ads.txt` are kept. A file type we have never seen defaults to kept.
    * `replace` — the whole tree becomes the draft. **Destructive.**
    * `wordpress` — a WordPress or WooCommerce site on our own hosting only, and its default: the draft
    is built inside WordPress as a block theme plus one real page per built page, with the home page as
    the front page. Idempotent (a retry updates the same pages), never deletes a post, page, plugin or
    theme, needs no typed confirmation, and takes a full backup first. Undo is restoring that backup.

    A `replace` requires `confirm_hostname` to equal the site's own primary domain, typed. A boolean
    flag would be satisfied by any client that set it — including a retry and every future caller that
    copied the previous request body — so it would confirm that a field exists rather than that a human
    read the domain.

    Anything that would overwrite live files takes a **full backup first** and waits for it to finish.
    That includes a `revamp` that happens to overwrite real pages: the requirement is keyed on what the
    publication does, not on which word was chosen. A site whose hosting cannot produce a backup is
    refused rather than published, because we cannot make the change reversible there.

    One live publication per destination at a time; a second is refused with `409`.

    Requires `hosting.deploy.manage`, and the target site is scoped by that same authority.

    Args:
        site_build_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteMakerPublishRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteMakerPublicationEnvelope
    """

    return sync_detailed(
        site_build_id=site_build_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    site_build_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SiteMakerPublishRequest,
) -> Response[Error | SiteMakerPublicationEnvelope]:
    """Publish a draft to a destination, taking a backup first when it destroys.

     Starts a durable publication and returns **202**, not 201: the work has been accepted and is
    running. A 201 would say the site is published when the backup has not started, and a customer reads
    "created" as "done".

    A destination `listSiteBuildTargets` marks `publishable: false` (no repository on a WordPress or PHP
    fleet site, or a static site still being set up) is refused with `not_publishable` before any row or
    backup is created (s1014 L57).

    `disposition` decides what happens to whatever is already on the destination:

    * `add_to` — every existing file is kept byte-for-byte and only new paths are written. A collision
    is **renamed** (`about.html` becomes `about-new.html`), never merged and never overwritten.
    * `revamp` — markup, stylesheets and scripts are replaced; content, data files and `robots.txt`,
    `sitemap.xml`, `.htaccess` and `ads.txt` are kept. A file type we have never seen defaults to kept.
    * `replace` — the whole tree becomes the draft. **Destructive.**
    * `wordpress` — a WordPress or WooCommerce site on our own hosting only, and its default: the draft
    is built inside WordPress as a block theme plus one real page per built page, with the home page as
    the front page. Idempotent (a retry updates the same pages), never deletes a post, page, plugin or
    theme, needs no typed confirmation, and takes a full backup first. Undo is restoring that backup.

    A `replace` requires `confirm_hostname` to equal the site's own primary domain, typed. A boolean
    flag would be satisfied by any client that set it — including a retry and every future caller that
    copied the previous request body — so it would confirm that a field exists rather than that a human
    read the domain.

    Anything that would overwrite live files takes a **full backup first** and waits for it to finish.
    That includes a `revamp` that happens to overwrite real pages: the requirement is keyed on what the
    publication does, not on which word was chosen. A site whose hosting cannot produce a backup is
    refused rather than published, because we cannot make the change reversible there.

    One live publication per destination at a time; a second is refused with `409`.

    Requires `hosting.deploy.manage`, and the target site is scoped by that same authority.

    Args:
        site_build_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteMakerPublishRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteMakerPublicationEnvelope]
    """

    kwargs = _get_kwargs(
        site_build_id=site_build_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_build_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SiteMakerPublishRequest,
) -> Error | SiteMakerPublicationEnvelope | None:
    """Publish a draft to a destination, taking a backup first when it destroys.

     Starts a durable publication and returns **202**, not 201: the work has been accepted and is
    running. A 201 would say the site is published when the backup has not started, and a customer reads
    "created" as "done".

    A destination `listSiteBuildTargets` marks `publishable: false` (no repository on a WordPress or PHP
    fleet site, or a static site still being set up) is refused with `not_publishable` before any row or
    backup is created (s1014 L57).

    `disposition` decides what happens to whatever is already on the destination:

    * `add_to` — every existing file is kept byte-for-byte and only new paths are written. A collision
    is **renamed** (`about.html` becomes `about-new.html`), never merged and never overwritten.
    * `revamp` — markup, stylesheets and scripts are replaced; content, data files and `robots.txt`,
    `sitemap.xml`, `.htaccess` and `ads.txt` are kept. A file type we have never seen defaults to kept.
    * `replace` — the whole tree becomes the draft. **Destructive.**
    * `wordpress` — a WordPress or WooCommerce site on our own hosting only, and its default: the draft
    is built inside WordPress as a block theme plus one real page per built page, with the home page as
    the front page. Idempotent (a retry updates the same pages), never deletes a post, page, plugin or
    theme, needs no typed confirmation, and takes a full backup first. Undo is restoring that backup.

    A `replace` requires `confirm_hostname` to equal the site's own primary domain, typed. A boolean
    flag would be satisfied by any client that set it — including a retry and every future caller that
    copied the previous request body — so it would confirm that a field exists rather than that a human
    read the domain.

    Anything that would overwrite live files takes a **full backup first** and waits for it to finish.
    That includes a `revamp` that happens to overwrite real pages: the requirement is keyed on what the
    publication does, not on which word was chosen. A site whose hosting cannot produce a backup is
    refused rather than published, because we cannot make the change reversible there.

    One live publication per destination at a time; a second is refused with `409`.

    Requires `hosting.deploy.manage`, and the target site is scoped by that same authority.

    Args:
        site_build_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteMakerPublishRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteMakerPublicationEnvelope
    """

    return (
        await asyncio_detailed(
            site_build_id=site_build_id,
            client=client,
            body=body,
        )
    ).parsed
