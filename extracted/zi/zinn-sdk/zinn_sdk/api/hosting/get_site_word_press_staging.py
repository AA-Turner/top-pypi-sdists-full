from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_word_press_staging import SiteWordPressStaging
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/wordpress/staging".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteWordPressStaging | None:
    if response.status_code == 200:
        response_200 = SiteWordPressStaging.from_dict(response.json())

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
) -> Response[Error | SiteWordPressStaging]:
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
) -> Response[Error | SiteWordPressStaging]:
    """Get a site's staging copies (any stageable hosting type).

     The staging copies of the site, and whether staging may be used at all. `permitted` travels beside
    `data` because they are different sentences to a customer: *"your plan does not include staging"*
    and *"you have not made a staging copy yet"* need different copy and different buttons, and
    collapsing them into an empty list produces wording that is wrong for one of the two cases in 58
    languages.

    `404` for a site whose platform has no staging to manage. Requires `sites.view`.

    ⭐ **Every stageable hosting type, not only WordPress** (owner 2026-11-05). Despite the `wordpress`
    segment, which is kept so existing SDKs and integrations keep working, this path serves WordPress,
    WooCommerce, plain PHP, static (PBN included), Node, headless CMS, Joomla and the other one-click
    PHP applications, Nextcloud, ownCloud, Python, Ruby and .NET. WordPress and WooCommerce (and a PHP
    site with a WordPress inside it) are copied with WordPress's own tools; every other stack is copied
    as a whole application (files, its own database and database user, and its stored address moved to
    the staging address). A stack that cannot have a staging copy is refused `422` with a sentence that
    names the reason, and a non-WordPress stack is refused `422` when the site is not on the Zinn®
    fleet.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteWordPressStaging]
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
) -> Error | SiteWordPressStaging | None:
    """Get a site's staging copies (any stageable hosting type).

     The staging copies of the site, and whether staging may be used at all. `permitted` travels beside
    `data` because they are different sentences to a customer: *"your plan does not include staging"*
    and *"you have not made a staging copy yet"* need different copy and different buttons, and
    collapsing them into an empty list produces wording that is wrong for one of the two cases in 58
    languages.

    `404` for a site whose platform has no staging to manage. Requires `sites.view`.

    ⭐ **Every stageable hosting type, not only WordPress** (owner 2026-11-05). Despite the `wordpress`
    segment, which is kept so existing SDKs and integrations keep working, this path serves WordPress,
    WooCommerce, plain PHP, static (PBN included), Node, headless CMS, Joomla and the other one-click
    PHP applications, Nextcloud, ownCloud, Python, Ruby and .NET. WordPress and WooCommerce (and a PHP
    site with a WordPress inside it) are copied with WordPress's own tools; every other stack is copied
    as a whole application (files, its own database and database user, and its stored address moved to
    the staging address). A stack that cannot have a staging copy is refused `422` with a sentence that
    names the reason, and a non-WordPress stack is refused `422` when the site is not on the Zinn®
    fleet.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteWordPressStaging
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteWordPressStaging]:
    """Get a site's staging copies (any stageable hosting type).

     The staging copies of the site, and whether staging may be used at all. `permitted` travels beside
    `data` because they are different sentences to a customer: *"your plan does not include staging"*
    and *"you have not made a staging copy yet"* need different copy and different buttons, and
    collapsing them into an empty list produces wording that is wrong for one of the two cases in 58
    languages.

    `404` for a site whose platform has no staging to manage. Requires `sites.view`.

    ⭐ **Every stageable hosting type, not only WordPress** (owner 2026-11-05). Despite the `wordpress`
    segment, which is kept so existing SDKs and integrations keep working, this path serves WordPress,
    WooCommerce, plain PHP, static (PBN included), Node, headless CMS, Joomla and the other one-click
    PHP applications, Nextcloud, ownCloud, Python, Ruby and .NET. WordPress and WooCommerce (and a PHP
    site with a WordPress inside it) are copied with WordPress's own tools; every other stack is copied
    as a whole application (files, its own database and database user, and its stored address moved to
    the staging address). A stack that cannot have a staging copy is refused `422` with a sentence that
    names the reason, and a non-WordPress stack is refused `422` when the site is not on the Zinn®
    fleet.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteWordPressStaging]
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
) -> Error | SiteWordPressStaging | None:
    """Get a site's staging copies (any stageable hosting type).

     The staging copies of the site, and whether staging may be used at all. `permitted` travels beside
    `data` because they are different sentences to a customer: *"your plan does not include staging"*
    and *"you have not made a staging copy yet"* need different copy and different buttons, and
    collapsing them into an empty list produces wording that is wrong for one of the two cases in 58
    languages.

    `404` for a site whose platform has no staging to manage. Requires `sites.view`.

    ⭐ **Every stageable hosting type, not only WordPress** (owner 2026-11-05). Despite the `wordpress`
    segment, which is kept so existing SDKs and integrations keep working, this path serves WordPress,
    WooCommerce, plain PHP, static (PBN included), Node, headless CMS, Joomla and the other one-click
    PHP applications, Nextcloud, ownCloud, Python, Ruby and .NET. WordPress and WooCommerce (and a PHP
    site with a WordPress inside it) are copied with WordPress's own tools; every other stack is copied
    as a whole application (files, its own database and database user, and its stored address moved to
    the staging address). A stack that cannot have a staging copy is refused `422` with a sentence that
    names the reason, and a non-WordPress stack is refused `422` when the site is not on the Zinn®
    fleet.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteWordPressStaging
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
