from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.map_site_word_press_network_site_domain_body import MapSiteWordPressNetworkSiteDomainBody
from ...models.map_site_word_press_network_site_domain_response_202 import MapSiteWordPressNetworkSiteDomainResponse202
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    blog_id: int,
    *,
    body: MapSiteWordPressNetworkSiteDomainBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/sites/{site_id}/wordpress/network/sites/{blog_id}/domain".format(
            site_id=quote(str(site_id), safe=""),
            blog_id=quote(str(blog_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MapSiteWordPressNetworkSiteDomainResponse202 | None:
    if response.status_code == 202:
        response_202 = MapSiteWordPressNetworkSiteDomainResponse202.from_dict(response.json())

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
) -> Response[Error | MapSiteWordPressNetworkSiteDomainResponse202]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    site_id: UUID,
    blog_id: int,
    *,
    client: AuthenticatedClient | Client,
    body: MapSiteWordPressNetworkSiteDomainBody,
) -> Response[Error | MapSiteWordPressNetworkSiteDomainResponse202]:
    """Serve a multisite sub-site on its own domain.

     Gives one sub-site of the site's multisite network its own domain (ANS-060). The sub-site's address
    and its `home`/`siteurl` move to `https://<domain>/` with one `wp eval`, the name is added to the
    site's aliases so the web server answers on it and its certificate covers it, and a certificate run
    starts. When the organisation's own DNS zone holds the name and it has no address record yet, an `A`
    record is added (`dns.status: written`); when it already resolves it is left alone (`exists`);
    otherwise `dns.status` is `customer` and `dns.value` is the address to point an `A` record at. The
    main site (`blogId` 1), the network's own domain and a name another site uses are refused (`422`).
    Mapping a sub-site again retires its previous name.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        blog_id (int):
        body (MapSiteWordPressNetworkSiteDomainBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MapSiteWordPressNetworkSiteDomainResponse202]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        blog_id=blog_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    blog_id: int,
    *,
    client: AuthenticatedClient | Client,
    body: MapSiteWordPressNetworkSiteDomainBody,
) -> Error | MapSiteWordPressNetworkSiteDomainResponse202 | None:
    """Serve a multisite sub-site on its own domain.

     Gives one sub-site of the site's multisite network its own domain (ANS-060). The sub-site's address
    and its `home`/`siteurl` move to `https://<domain>/` with one `wp eval`, the name is added to the
    site's aliases so the web server answers on it and its certificate covers it, and a certificate run
    starts. When the organisation's own DNS zone holds the name and it has no address record yet, an `A`
    record is added (`dns.status: written`); when it already resolves it is left alone (`exists`);
    otherwise `dns.status` is `customer` and `dns.value` is the address to point an `A` record at. The
    main site (`blogId` 1), the network's own domain and a name another site uses are refused (`422`).
    Mapping a sub-site again retires its previous name.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        blog_id (int):
        body (MapSiteWordPressNetworkSiteDomainBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MapSiteWordPressNetworkSiteDomainResponse202
    """

    return sync_detailed(
        site_id=site_id,
        blog_id=blog_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    blog_id: int,
    *,
    client: AuthenticatedClient | Client,
    body: MapSiteWordPressNetworkSiteDomainBody,
) -> Response[Error | MapSiteWordPressNetworkSiteDomainResponse202]:
    """Serve a multisite sub-site on its own domain.

     Gives one sub-site of the site's multisite network its own domain (ANS-060). The sub-site's address
    and its `home`/`siteurl` move to `https://<domain>/` with one `wp eval`, the name is added to the
    site's aliases so the web server answers on it and its certificate covers it, and a certificate run
    starts. When the organisation's own DNS zone holds the name and it has no address record yet, an `A`
    record is added (`dns.status: written`); when it already resolves it is left alone (`exists`);
    otherwise `dns.status` is `customer` and `dns.value` is the address to point an `A` record at. The
    main site (`blogId` 1), the network's own domain and a name another site uses are refused (`422`).
    Mapping a sub-site again retires its previous name.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        blog_id (int):
        body (MapSiteWordPressNetworkSiteDomainBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MapSiteWordPressNetworkSiteDomainResponse202]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        blog_id=blog_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    blog_id: int,
    *,
    client: AuthenticatedClient | Client,
    body: MapSiteWordPressNetworkSiteDomainBody,
) -> Error | MapSiteWordPressNetworkSiteDomainResponse202 | None:
    """Serve a multisite sub-site on its own domain.

     Gives one sub-site of the site's multisite network its own domain (ANS-060). The sub-site's address
    and its `home`/`siteurl` move to `https://<domain>/` with one `wp eval`, the name is added to the
    site's aliases so the web server answers on it and its certificate covers it, and a certificate run
    starts. When the organisation's own DNS zone holds the name and it has no address record yet, an `A`
    record is added (`dns.status: written`); when it already resolves it is left alone (`exists`);
    otherwise `dns.status` is `customer` and `dns.value` is the address to point an `A` record at. The
    main site (`blogId` 1), the network's own domain and a name another site uses are refused (`422`).
    Mapping a sub-site again retires its previous name.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        blog_id (int):
        body (MapSiteWordPressNetworkSiteDomainBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MapSiteWordPressNetworkSiteDomainResponse202
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            blog_id=blog_id,
            client=client,
            body=body,
        )
    ).parsed
