from http import HTTPStatus
from typing import Any, cast

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.php_version_catalog_list import PhpVersionCatalogList
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    product_line: str | Unset = UNSET,
    if_none_match: str | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(if_none_match, Unset):
        headers["If-None-Match"] = str(if_none_match)

    params: dict[str, Any] = {}

    params["product_line"] = product_line

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/catalog/php-versions",
        "params": params,
    }

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Any | Error | PhpVersionCatalogList | None:
    if response.status_code == 200:
        response_200 = PhpVersionCatalogList.from_dict(response.json())

        return response_200

    if response.status_code == 304:
        response_304 = cast(Any, None)
        return response_304

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Any | Error | PhpVersionCatalogList]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    product_line: str | Unset = UNSET,
    if_none_match: str | Unset = UNSET,
) -> Response[Any | Error | PhpVersionCatalogList]:
    """List the PHP versions offered to new sites.

     The PHP versions a new site can be created with, each with its support `status` (`active` current
    line, `hardened_legacy` CloudLinux-patched alt-php, `eol`), whether it is the default, and the
    product lines it is offered on. **Public** catalog reference data — no auth, no tenant scope. Only
    versions offered to new sites appear; a version retired for new sites (grandfathered on existing
    sites) is omitted. `?product_line=` narrows to one line (an unknown code yields an empty list, never
    an error). Cacheable exactly like `listCatalogPlans` (strong `ETag` + `max-age=60`).

    Args:
        product_line (str | Unset):
        if_none_match (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error | PhpVersionCatalogList]
    """

    kwargs = _get_kwargs(
        product_line=product_line,
        if_none_match=if_none_match,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    product_line: str | Unset = UNSET,
    if_none_match: str | Unset = UNSET,
) -> Any | Error | PhpVersionCatalogList | None:
    """List the PHP versions offered to new sites.

     The PHP versions a new site can be created with, each with its support `status` (`active` current
    line, `hardened_legacy` CloudLinux-patched alt-php, `eol`), whether it is the default, and the
    product lines it is offered on. **Public** catalog reference data — no auth, no tenant scope. Only
    versions offered to new sites appear; a version retired for new sites (grandfathered on existing
    sites) is omitted. `?product_line=` narrows to one line (an unknown code yields an empty list, never
    an error). Cacheable exactly like `listCatalogPlans` (strong `ETag` + `max-age=60`).

    Args:
        product_line (str | Unset):
        if_none_match (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error | PhpVersionCatalogList
    """

    return sync_detailed(
        client=client,
        product_line=product_line,
        if_none_match=if_none_match,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    product_line: str | Unset = UNSET,
    if_none_match: str | Unset = UNSET,
) -> Response[Any | Error | PhpVersionCatalogList]:
    """List the PHP versions offered to new sites.

     The PHP versions a new site can be created with, each with its support `status` (`active` current
    line, `hardened_legacy` CloudLinux-patched alt-php, `eol`), whether it is the default, and the
    product lines it is offered on. **Public** catalog reference data — no auth, no tenant scope. Only
    versions offered to new sites appear; a version retired for new sites (grandfathered on existing
    sites) is omitted. `?product_line=` narrows to one line (an unknown code yields an empty list, never
    an error). Cacheable exactly like `listCatalogPlans` (strong `ETag` + `max-age=60`).

    Args:
        product_line (str | Unset):
        if_none_match (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error | PhpVersionCatalogList]
    """

    kwargs = _get_kwargs(
        product_line=product_line,
        if_none_match=if_none_match,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    product_line: str | Unset = UNSET,
    if_none_match: str | Unset = UNSET,
) -> Any | Error | PhpVersionCatalogList | None:
    """List the PHP versions offered to new sites.

     The PHP versions a new site can be created with, each with its support `status` (`active` current
    line, `hardened_legacy` CloudLinux-patched alt-php, `eol`), whether it is the default, and the
    product lines it is offered on. **Public** catalog reference data — no auth, no tenant scope. Only
    versions offered to new sites appear; a version retired for new sites (grandfathered on existing
    sites) is omitted. `?product_line=` narrows to one line (an unknown code yields an empty list, never
    an error). Cacheable exactly like `listCatalogPlans` (strong `ETag` + `max-age=60`).

    Args:
        product_line (str | Unset):
        if_none_match (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error | PhpVersionCatalogList
    """

    return (
        await asyncio_detailed(
            client=client,
            product_line=product_line,
            if_none_match=if_none_match,
        )
    ).parsed
