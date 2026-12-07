from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.delete_site_body import DeleteSiteBody
from ...models.error import Error
from ...models.site_deletion import SiteDeletion
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: DeleteSiteBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "delete",
        "url": "/v1/sites/{site_id}".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SiteDeletion | None:
    if response.status_code == 202:
        response_202 = SiteDeletion.from_dict(response.json())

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


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SiteDeletion]:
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
    body: DeleteSiteBody,
) -> Response[Error | SiteDeletion]:
    """Schedule a site's permanent deletion.

     Starts the grace period after which the site, its vendor hosting package and everything on them are
    destroyed. Until this operation existed the driver could delete a package and the teardown workflow
    was in place, and a customer who wanted their own site gone had to open a ticket. The site is
    **not** suspended while the countdown runs — it serves normally, so waiting costs nothing.

    **Scheduled backups pause while the deletion is scheduled**: the daily and hourly backups skip the
    site, and its existing backups are kept. Cancelling the deletion (`cancelSiteDeletion`) resumes them
    with an immediate backup, so the gap closes the moment the customer keeps the site.

    ⛔ **This operation carries a request body on `DELETE`.** RFC 9110 permits it and it is deliberate:
    the typed confirmation must travel with the request that acts on it, because a "confirm" call
    followed by an unconfirmed delete is two requests and the second one is the whole vulnerability.
    `confirm_domain` is compared against `SiteDeletion.primary_domain` — case-insensitively, ignoring
    surrounding whitespace and a trailing root dot, and never against an alias.

    `202` and not `200`: nothing has been destroyed yet. The body is the same `SiteDeletion` resource
    `getSiteDeletion` returns, so the client renders the countdown from the server's answer rather than
    from what it asked for. A deletion already scheduled is `409`. A confirmation that does not match,
    an absent `confirm_domain`, or a site whose state does not allow deletion is `422`. `503` means the
    teardown could not be armed and **nothing was scheduled** — the request is safe to repeat.

    A site is deletable when something real stands behind it: a vendor hosting package, a placement on a
    fleet worker, an **edge-hosted project** (GitHub Pages, Cloudflare Pages and the other edge hosts —
    the teardown detaches the custom domain, deletes the project at the provider and withdraws the DNS
    records the platform published for it), a site whose provisioning failed before anything was placed,
    or a site imported from a connected server (only the dashboard row and our checks go; nothing on the
    machine is touched, and disconnecting that server schedules the same deletion). Anything else — a
    Zinn® VPS, or an edge site with no project recorded — has no such operation and returns `404`,
    exactly as an out-of-scope or unknown id does. Requires `sites.view` **and** `sites.delete`; the
    site lookup is scoped on `sites.delete`, so holding it in one organisation does not reach a site in
    another.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (DeleteSiteBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteDeletion]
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
    body: DeleteSiteBody,
) -> Error | SiteDeletion | None:
    """Schedule a site's permanent deletion.

     Starts the grace period after which the site, its vendor hosting package and everything on them are
    destroyed. Until this operation existed the driver could delete a package and the teardown workflow
    was in place, and a customer who wanted their own site gone had to open a ticket. The site is
    **not** suspended while the countdown runs — it serves normally, so waiting costs nothing.

    **Scheduled backups pause while the deletion is scheduled**: the daily and hourly backups skip the
    site, and its existing backups are kept. Cancelling the deletion (`cancelSiteDeletion`) resumes them
    with an immediate backup, so the gap closes the moment the customer keeps the site.

    ⛔ **This operation carries a request body on `DELETE`.** RFC 9110 permits it and it is deliberate:
    the typed confirmation must travel with the request that acts on it, because a "confirm" call
    followed by an unconfirmed delete is two requests and the second one is the whole vulnerability.
    `confirm_domain` is compared against `SiteDeletion.primary_domain` — case-insensitively, ignoring
    surrounding whitespace and a trailing root dot, and never against an alias.

    `202` and not `200`: nothing has been destroyed yet. The body is the same `SiteDeletion` resource
    `getSiteDeletion` returns, so the client renders the countdown from the server's answer rather than
    from what it asked for. A deletion already scheduled is `409`. A confirmation that does not match,
    an absent `confirm_domain`, or a site whose state does not allow deletion is `422`. `503` means the
    teardown could not be armed and **nothing was scheduled** — the request is safe to repeat.

    A site is deletable when something real stands behind it: a vendor hosting package, a placement on a
    fleet worker, an **edge-hosted project** (GitHub Pages, Cloudflare Pages and the other edge hosts —
    the teardown detaches the custom domain, deletes the project at the provider and withdraws the DNS
    records the platform published for it), a site whose provisioning failed before anything was placed,
    or a site imported from a connected server (only the dashboard row and our checks go; nothing on the
    machine is touched, and disconnecting that server schedules the same deletion). Anything else — a
    Zinn® VPS, or an edge site with no project recorded — has no such operation and returns `404`,
    exactly as an out-of-scope or unknown id does. Requires `sites.view` **and** `sites.delete`; the
    site lookup is scoped on `sites.delete`, so holding it in one organisation does not reach a site in
    another.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (DeleteSiteBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteDeletion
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
    body: DeleteSiteBody,
) -> Response[Error | SiteDeletion]:
    """Schedule a site's permanent deletion.

     Starts the grace period after which the site, its vendor hosting package and everything on them are
    destroyed. Until this operation existed the driver could delete a package and the teardown workflow
    was in place, and a customer who wanted their own site gone had to open a ticket. The site is
    **not** suspended while the countdown runs — it serves normally, so waiting costs nothing.

    **Scheduled backups pause while the deletion is scheduled**: the daily and hourly backups skip the
    site, and its existing backups are kept. Cancelling the deletion (`cancelSiteDeletion`) resumes them
    with an immediate backup, so the gap closes the moment the customer keeps the site.

    ⛔ **This operation carries a request body on `DELETE`.** RFC 9110 permits it and it is deliberate:
    the typed confirmation must travel with the request that acts on it, because a "confirm" call
    followed by an unconfirmed delete is two requests and the second one is the whole vulnerability.
    `confirm_domain` is compared against `SiteDeletion.primary_domain` — case-insensitively, ignoring
    surrounding whitespace and a trailing root dot, and never against an alias.

    `202` and not `200`: nothing has been destroyed yet. The body is the same `SiteDeletion` resource
    `getSiteDeletion` returns, so the client renders the countdown from the server's answer rather than
    from what it asked for. A deletion already scheduled is `409`. A confirmation that does not match,
    an absent `confirm_domain`, or a site whose state does not allow deletion is `422`. `503` means the
    teardown could not be armed and **nothing was scheduled** — the request is safe to repeat.

    A site is deletable when something real stands behind it: a vendor hosting package, a placement on a
    fleet worker, an **edge-hosted project** (GitHub Pages, Cloudflare Pages and the other edge hosts —
    the teardown detaches the custom domain, deletes the project at the provider and withdraws the DNS
    records the platform published for it), a site whose provisioning failed before anything was placed,
    or a site imported from a connected server (only the dashboard row and our checks go; nothing on the
    machine is touched, and disconnecting that server schedules the same deletion). Anything else — a
    Zinn® VPS, or an edge site with no project recorded — has no such operation and returns `404`,
    exactly as an out-of-scope or unknown id does. Requires `sites.view` **and** `sites.delete`; the
    site lookup is scoped on `sites.delete`, so holding it in one organisation does not reach a site in
    another.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (DeleteSiteBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteDeletion]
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
    body: DeleteSiteBody,
) -> Error | SiteDeletion | None:
    """Schedule a site's permanent deletion.

     Starts the grace period after which the site, its vendor hosting package and everything on them are
    destroyed. Until this operation existed the driver could delete a package and the teardown workflow
    was in place, and a customer who wanted their own site gone had to open a ticket. The site is
    **not** suspended while the countdown runs — it serves normally, so waiting costs nothing.

    **Scheduled backups pause while the deletion is scheduled**: the daily and hourly backups skip the
    site, and its existing backups are kept. Cancelling the deletion (`cancelSiteDeletion`) resumes them
    with an immediate backup, so the gap closes the moment the customer keeps the site.

    ⛔ **This operation carries a request body on `DELETE`.** RFC 9110 permits it and it is deliberate:
    the typed confirmation must travel with the request that acts on it, because a "confirm" call
    followed by an unconfirmed delete is two requests and the second one is the whole vulnerability.
    `confirm_domain` is compared against `SiteDeletion.primary_domain` — case-insensitively, ignoring
    surrounding whitespace and a trailing root dot, and never against an alias.

    `202` and not `200`: nothing has been destroyed yet. The body is the same `SiteDeletion` resource
    `getSiteDeletion` returns, so the client renders the countdown from the server's answer rather than
    from what it asked for. A deletion already scheduled is `409`. A confirmation that does not match,
    an absent `confirm_domain`, or a site whose state does not allow deletion is `422`. `503` means the
    teardown could not be armed and **nothing was scheduled** — the request is safe to repeat.

    A site is deletable when something real stands behind it: a vendor hosting package, a placement on a
    fleet worker, an **edge-hosted project** (GitHub Pages, Cloudflare Pages and the other edge hosts —
    the teardown detaches the custom domain, deletes the project at the provider and withdraws the DNS
    records the platform published for it), a site whose provisioning failed before anything was placed,
    or a site imported from a connected server (only the dashboard row and our checks go; nothing on the
    machine is touched, and disconnecting that server schedules the same deletion). Anything else — a
    Zinn® VPS, or an edge site with no project recorded — has no such operation and returns `404`,
    exactly as an out-of-scope or unknown id does. Requires `sites.view` **and** `sites.delete`; the
    site lookup is scoped on `sites.delete`, so holding it in one organisation does not reach a site in
    another.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (DeleteSiteBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteDeletion
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
