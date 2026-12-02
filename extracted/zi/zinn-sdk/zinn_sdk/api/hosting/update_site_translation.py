from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_translation import SiteTranslation
from ...models.site_translation_update import SiteTranslationUpdate
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: SiteTranslationUpdate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/sites/{site_id}/translation".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteTranslation | None:
    if response.status_code == 200:
        response_200 = SiteTranslation.from_dict(response.json())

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

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SiteTranslation]:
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
    body: SiteTranslationUpdate,
) -> Response[Error | SiteTranslation]:
    """Choose which languages this site serves to visitors.

     Sets `served_locales` — the languages whose URLs the site publishes.

    **This does not buy or spend anything.** Every language is translated already: the tier includes all
    of them and the words were paid for at extraction, so switching one on is instant and switching one
    off costs nothing and destroys nothing. It is a publishing decision, not a purchase, which is why it
    needs `sites.translation.manage` and not a billing scope.

    **The site picks the change up on its next sync, not in this request.** The Zinn® Translate plugin
    reads this list from `getSiteTranslationServed` when it connects and then hourly, so a language
    switched on here gets its web addresses within the hour. ⛔ Until 2026-09-17 nothing read this column
    at all and the dashboard said *"your site is serving those languages now"* (D26430, D26950).

    ⛔ An empty list means the site serves **no** translated URLs — it does not mean "all". Publishing 57
    new indexed URL trees on someone's domain because a field was empty is an SEO event they did not ask
    for and cannot easily undo.

    A locale that is not in the platform's registry is a `422` naming it, never a silent drop: a typo
    that vanishes is how a customer waits a week for a language they believe they enabled. Requires
    `sites.translation.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteTranslationUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteTranslation]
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
    body: SiteTranslationUpdate,
) -> Error | SiteTranslation | None:
    """Choose which languages this site serves to visitors.

     Sets `served_locales` — the languages whose URLs the site publishes.

    **This does not buy or spend anything.** Every language is translated already: the tier includes all
    of them and the words were paid for at extraction, so switching one on is instant and switching one
    off costs nothing and destroys nothing. It is a publishing decision, not a purchase, which is why it
    needs `sites.translation.manage` and not a billing scope.

    **The site picks the change up on its next sync, not in this request.** The Zinn® Translate plugin
    reads this list from `getSiteTranslationServed` when it connects and then hourly, so a language
    switched on here gets its web addresses within the hour. ⛔ Until 2026-09-17 nothing read this column
    at all and the dashboard said *"your site is serving those languages now"* (D26430, D26950).

    ⛔ An empty list means the site serves **no** translated URLs — it does not mean "all". Publishing 57
    new indexed URL trees on someone's domain because a field was empty is an SEO event they did not ask
    for and cannot easily undo.

    A locale that is not in the platform's registry is a `422` naming it, never a silent drop: a typo
    that vanishes is how a customer waits a week for a language they believe they enabled. Requires
    `sites.translation.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteTranslationUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteTranslation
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
    body: SiteTranslationUpdate,
) -> Response[Error | SiteTranslation]:
    """Choose which languages this site serves to visitors.

     Sets `served_locales` — the languages whose URLs the site publishes.

    **This does not buy or spend anything.** Every language is translated already: the tier includes all
    of them and the words were paid for at extraction, so switching one on is instant and switching one
    off costs nothing and destroys nothing. It is a publishing decision, not a purchase, which is why it
    needs `sites.translation.manage` and not a billing scope.

    **The site picks the change up on its next sync, not in this request.** The Zinn® Translate plugin
    reads this list from `getSiteTranslationServed` when it connects and then hourly, so a language
    switched on here gets its web addresses within the hour. ⛔ Until 2026-09-17 nothing read this column
    at all and the dashboard said *"your site is serving those languages now"* (D26430, D26950).

    ⛔ An empty list means the site serves **no** translated URLs — it does not mean "all". Publishing 57
    new indexed URL trees on someone's domain because a field was empty is an SEO event they did not ask
    for and cannot easily undo.

    A locale that is not in the platform's registry is a `422` naming it, never a silent drop: a typo
    that vanishes is how a customer waits a week for a language they believe they enabled. Requires
    `sites.translation.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteTranslationUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteTranslation]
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
    body: SiteTranslationUpdate,
) -> Error | SiteTranslation | None:
    """Choose which languages this site serves to visitors.

     Sets `served_locales` — the languages whose URLs the site publishes.

    **This does not buy or spend anything.** Every language is translated already: the tier includes all
    of them and the words were paid for at extraction, so switching one on is instant and switching one
    off costs nothing and destroys nothing. It is a publishing decision, not a purchase, which is why it
    needs `sites.translation.manage` and not a billing scope.

    **The site picks the change up on its next sync, not in this request.** The Zinn® Translate plugin
    reads this list from `getSiteTranslationServed` when it connects and then hourly, so a language
    switched on here gets its web addresses within the hour. ⛔ Until 2026-09-17 nothing read this column
    at all and the dashboard said *"your site is serving those languages now"* (D26430, D26950).

    ⛔ An empty list means the site serves **no** translated URLs — it does not mean "all". Publishing 57
    new indexed URL trees on someone's domain because a field was empty is an SEO event they did not ask
    for and cannot easily undo.

    A locale that is not in the platform's registry is a `422` naming it, never a silent drop: a typo
    that vanishes is how a customer waits a week for a language they believe they enabled. Requires
    `sites.translation.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteTranslationUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteTranslation
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
