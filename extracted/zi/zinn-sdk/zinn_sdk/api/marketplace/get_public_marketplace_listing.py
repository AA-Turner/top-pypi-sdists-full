from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.marketplace_public_listing import MarketplacePublicListing
from ...types import UNSET, Response, Unset


def _get_kwargs(
    vertical: str,
    slug: str,
    *,
    locale: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["locale"] = locale

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/marketplace/{vertical}/{slug}".format(
            vertical=quote(str(vertical), safe=""),
            slug=quote(str(slug), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MarketplacePublicListing | None:
    if response.status_code == 200:
        response_200 = MarketplacePublicListing.from_dict(response.json())

        return response_200

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 410:
        response_410 = Error.from_dict(response.json())

        return response_410

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | MarketplacePublicListing]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    vertical: str,
    slug: str,
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
) -> Response[Error | MarketplacePublicListing]:
    """One live Zinn®, as anyone sees it.

     Members-only sections (adult) are absent for an anonymous caller and listed for a signed-in one
    (bearer token); such a response is Cache-Control private. Anonymous and SINGLE-VARIANT. No user-
    agent branch, no `Vary: Cookie`, no signed-in mode — §3's rule is that Googlebot must see exactly
    what an anonymous visitor sees.

    A `domain` renders as `site****.com`; a `url` or `file` does not render at all. The full value is
    not in the tables this reads.

    ⛔ An unknown field kind is SKIPPED, never degraded to text: a page served by a newer engine than the
    deployed bundle must not print `12000` for a money field whose truth is `$120.00`, because a visitor
    has no way to tell a wrong number from a right one.

    ⛔ A listing whose stamped schema version has no history row is a **404**, not a render against the
    type's current head. Quietly showing different facts is worse than showing nothing.

    A listing that MOVED vertical (s1014 J40: the V1 import moved V1's guest posts from Link building to
    Guest posts) is still answered at its OLD address, with its new `marketplace_key`; a caller that
    sees a key other than the vertical it asked for should treat the old URL as permanently moved (the
    public site 301s).

    Args:
        vertical (str):
        slug (str):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplacePublicListing]
    """

    kwargs = _get_kwargs(
        vertical=vertical,
        slug=slug,
        locale=locale,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    vertical: str,
    slug: str,
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
) -> Error | MarketplacePublicListing | None:
    """One live Zinn®, as anyone sees it.

     Members-only sections (adult) are absent for an anonymous caller and listed for a signed-in one
    (bearer token); such a response is Cache-Control private. Anonymous and SINGLE-VARIANT. No user-
    agent branch, no `Vary: Cookie`, no signed-in mode — §3's rule is that Googlebot must see exactly
    what an anonymous visitor sees.

    A `domain` renders as `site****.com`; a `url` or `file` does not render at all. The full value is
    not in the tables this reads.

    ⛔ An unknown field kind is SKIPPED, never degraded to text: a page served by a newer engine than the
    deployed bundle must not print `12000` for a money field whose truth is `$120.00`, because a visitor
    has no way to tell a wrong number from a right one.

    ⛔ A listing whose stamped schema version has no history row is a **404**, not a render against the
    type's current head. Quietly showing different facts is worse than showing nothing.

    A listing that MOVED vertical (s1014 J40: the V1 import moved V1's guest posts from Link building to
    Guest posts) is still answered at its OLD address, with its new `marketplace_key`; a caller that
    sees a key other than the vertical it asked for should treat the old URL as permanently moved (the
    public site 301s).

    Args:
        vertical (str):
        slug (str):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplacePublicListing
    """

    return sync_detailed(
        vertical=vertical,
        slug=slug,
        client=client,
        locale=locale,
    ).parsed


async def asyncio_detailed(
    vertical: str,
    slug: str,
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
) -> Response[Error | MarketplacePublicListing]:
    """One live Zinn®, as anyone sees it.

     Members-only sections (adult) are absent for an anonymous caller and listed for a signed-in one
    (bearer token); such a response is Cache-Control private. Anonymous and SINGLE-VARIANT. No user-
    agent branch, no `Vary: Cookie`, no signed-in mode — §3's rule is that Googlebot must see exactly
    what an anonymous visitor sees.

    A `domain` renders as `site****.com`; a `url` or `file` does not render at all. The full value is
    not in the tables this reads.

    ⛔ An unknown field kind is SKIPPED, never degraded to text: a page served by a newer engine than the
    deployed bundle must not print `12000` for a money field whose truth is `$120.00`, because a visitor
    has no way to tell a wrong number from a right one.

    ⛔ A listing whose stamped schema version has no history row is a **404**, not a render against the
    type's current head. Quietly showing different facts is worse than showing nothing.

    A listing that MOVED vertical (s1014 J40: the V1 import moved V1's guest posts from Link building to
    Guest posts) is still answered at its OLD address, with its new `marketplace_key`; a caller that
    sees a key other than the vertical it asked for should treat the old URL as permanently moved (the
    public site 301s).

    Args:
        vertical (str):
        slug (str):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplacePublicListing]
    """

    kwargs = _get_kwargs(
        vertical=vertical,
        slug=slug,
        locale=locale,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    vertical: str,
    slug: str,
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
) -> Error | MarketplacePublicListing | None:
    """One live Zinn®, as anyone sees it.

     Members-only sections (adult) are absent for an anonymous caller and listed for a signed-in one
    (bearer token); such a response is Cache-Control private. Anonymous and SINGLE-VARIANT. No user-
    agent branch, no `Vary: Cookie`, no signed-in mode — §3's rule is that Googlebot must see exactly
    what an anonymous visitor sees.

    A `domain` renders as `site****.com`; a `url` or `file` does not render at all. The full value is
    not in the tables this reads.

    ⛔ An unknown field kind is SKIPPED, never degraded to text: a page served by a newer engine than the
    deployed bundle must not print `12000` for a money field whose truth is `$120.00`, because a visitor
    has no way to tell a wrong number from a right one.

    ⛔ A listing whose stamped schema version has no history row is a **404**, not a render against the
    type's current head. Quietly showing different facts is worse than showing nothing.

    A listing that MOVED vertical (s1014 J40: the V1 import moved V1's guest posts from Link building to
    Guest posts) is still answered at its OLD address, with its new `marketplace_key`; a caller that
    sees a key other than the vertical it asked for should treat the old URL as permanently moved (the
    public site 301s).

    Args:
        vertical (str):
        slug (str):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplacePublicListing
    """

    return (
        await asyncio_detailed(
            vertical=vertical,
            slug=slug,
            client=client,
            locale=locale,
        )
    ).parsed
