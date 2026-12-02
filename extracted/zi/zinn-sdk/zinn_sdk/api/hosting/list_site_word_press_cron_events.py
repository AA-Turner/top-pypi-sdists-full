from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_word_press_cron_event_list import SiteWordPressCronEventList
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/wordpress/cron".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteWordPressCronEventList | None:
    if response.status_code == 200:
        response_200 = SiteWordPressCronEventList.from_dict(response.json())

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
) -> Response[Error | SiteWordPressCronEventList]:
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
) -> Response[Error | SiteWordPressCronEventList]:
    """List a site's scheduled WordPress tasks.

     Every task in WordPress's own scheduler, soonest first, with when each is next due.

    `runner` says who runs them: on our fleet a real cron line runs WordPress's scheduler every few
    minutes (`zinn_runs: true`, `every_minutes`), read from the site's crontab.

    ⛔⛔ **This is the read that explains a site nobody can explain.** WP-cron does not run on a timer —
    WordPress fires it on an inbound page view — so a site with no traffic never runs it, and the
    customer sees no scheduled posts, no plugin licence renewals and **no error anywhere**. Every other
    control we own reports the site as healthy, because it is. A stuck queue is only visible if
    something looks at the queue.

    `next_run_relative` is the scheduler's own human phrasing ("13 hours", "now") carried through
    unchanged beside the machine timestamp, rather than a second derivation of "when" that would drift
    from it on every refresh.

    ⛔ The **read is not gated** on the capability, so a client can render *"scheduled tasks are not
    available on this line"* alongside whatever it does know. this platform publishes no cron endpoint
    at any path, so this returns an empty list there and `wp_cron` is `false` on the capability map.
    Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteWordPressCronEventList]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SiteWordPressCronEventList | None:
    """List a site's scheduled WordPress tasks.

     Every task in WordPress's own scheduler, soonest first, with when each is next due.

    `runner` says who runs them: on our fleet a real cron line runs WordPress's scheduler every few
    minutes (`zinn_runs: true`, `every_minutes`), read from the site's crontab.

    ⛔⛔ **This is the read that explains a site nobody can explain.** WP-cron does not run on a timer —
    WordPress fires it on an inbound page view — so a site with no traffic never runs it, and the
    customer sees no scheduled posts, no plugin licence renewals and **no error anywhere**. Every other
    control we own reports the site as healthy, because it is. A stuck queue is only visible if
    something looks at the queue.

    `next_run_relative` is the scheduler's own human phrasing ("13 hours", "now") carried through
    unchanged beside the machine timestamp, rather than a second derivation of "when" that would drift
    from it on every refresh.

    ⛔ The **read is not gated** on the capability, so a client can render *"scheduled tasks are not
    available on this line"* alongside whatever it does know. this platform publishes no cron endpoint
    at any path, so this returns an empty list there and `wp_cron` is `false` on the capability map.
    Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteWordPressCronEventList
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteWordPressCronEventList]:
    """List a site's scheduled WordPress tasks.

     Every task in WordPress's own scheduler, soonest first, with when each is next due.

    `runner` says who runs them: on our fleet a real cron line runs WordPress's scheduler every few
    minutes (`zinn_runs: true`, `every_minutes`), read from the site's crontab.

    ⛔⛔ **This is the read that explains a site nobody can explain.** WP-cron does not run on a timer —
    WordPress fires it on an inbound page view — so a site with no traffic never runs it, and the
    customer sees no scheduled posts, no plugin licence renewals and **no error anywhere**. Every other
    control we own reports the site as healthy, because it is. A stuck queue is only visible if
    something looks at the queue.

    `next_run_relative` is the scheduler's own human phrasing ("13 hours", "now") carried through
    unchanged beside the machine timestamp, rather than a second derivation of "when" that would drift
    from it on every refresh.

    ⛔ The **read is not gated** on the capability, so a client can render *"scheduled tasks are not
    available on this line"* alongside whatever it does know. this platform publishes no cron endpoint
    at any path, so this returns an empty list there and `wp_cron` is `false` on the capability map.
    Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteWordPressCronEventList]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SiteWordPressCronEventList | None:
    """List a site's scheduled WordPress tasks.

     Every task in WordPress's own scheduler, soonest first, with when each is next due.

    `runner` says who runs them: on our fleet a real cron line runs WordPress's scheduler every few
    minutes (`zinn_runs: true`, `every_minutes`), read from the site's crontab.

    ⛔⛔ **This is the read that explains a site nobody can explain.** WP-cron does not run on a timer —
    WordPress fires it on an inbound page view — so a site with no traffic never runs it, and the
    customer sees no scheduled posts, no plugin licence renewals and **no error anywhere**. Every other
    control we own reports the site as healthy, because it is. A stuck queue is only visible if
    something looks at the queue.

    `next_run_relative` is the scheduler's own human phrasing ("13 hours", "now") carried through
    unchanged beside the machine timestamp, rather than a second derivation of "when" that would drift
    from it on every refresh.

    ⛔ The **read is not gated** on the capability, so a client can render *"scheduled tasks are not
    available on this line"* alongside whatever it does know. this platform publishes no cron endpoint
    at any path, so this returns an empty list there and `wp_cron` is `false` on the capability map.
    Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteWordPressCronEventList
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
