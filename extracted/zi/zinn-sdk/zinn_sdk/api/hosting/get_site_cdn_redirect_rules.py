from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_cdn_redirect_rules import SiteCdnRedirectRules
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/cdn/redirect-rules".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteCdnRedirectRules | None:
    if response.status_code == 200:
        response_200 = SiteCdnRedirectRules.from_dict(response.json())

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

    if response.status_code == 502:
        response_502 = Error.from_dict(response.json())

        return response_502

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SiteCdnRedirectRules]:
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
) -> Response[Error | SiteCdnRedirectRules]:
    """List a site's own edge redirects.

     The redirects the customer wrote for this site, in order, and how many the site's network plan holds
    (`max_rules`, the current rules included). Our canonical-host (www / non-www) redirect is never
    listed here.

    `supported` is `false` when the site's network zone is shared with other sites or the provider has
    no redirect rules, unless the site runs on the customer's own cloud server: then the rules live at
    the server itself (the site's `.htaccess`, live on the next request) and `supported` is `true`.
    Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteCdnRedirectRules]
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
) -> Error | SiteCdnRedirectRules | None:
    """List a site's own edge redirects.

     The redirects the customer wrote for this site, in order, and how many the site's network plan holds
    (`max_rules`, the current rules included). Our canonical-host (www / non-www) redirect is never
    listed here.

    `supported` is `false` when the site's network zone is shared with other sites or the provider has
    no redirect rules, unless the site runs on the customer's own cloud server: then the rules live at
    the server itself (the site's `.htaccess`, live on the next request) and `supported` is `true`.
    Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteCdnRedirectRules
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteCdnRedirectRules]:
    """List a site's own edge redirects.

     The redirects the customer wrote for this site, in order, and how many the site's network plan holds
    (`max_rules`, the current rules included). Our canonical-host (www / non-www) redirect is never
    listed here.

    `supported` is `false` when the site's network zone is shared with other sites or the provider has
    no redirect rules, unless the site runs on the customer's own cloud server: then the rules live at
    the server itself (the site's `.htaccess`, live on the next request) and `supported` is `true`.
    Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteCdnRedirectRules]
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
) -> Error | SiteCdnRedirectRules | None:
    """List a site's own edge redirects.

     The redirects the customer wrote for this site, in order, and how many the site's network plan holds
    (`max_rules`, the current rules included). Our canonical-host (www / non-www) redirect is never
    listed here.

    `supported` is `false` when the site's network zone is shared with other sites or the provider has
    no redirect rules, unless the site runs on the customer's own cloud server: then the rules live at
    the server itself (the site's `.htaccess`, live on the next request) and `supported` is `true`.
    Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteCdnRedirectRules
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
