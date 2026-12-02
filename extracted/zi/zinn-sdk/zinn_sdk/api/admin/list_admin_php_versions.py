from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_php_version_list import AdminPhpVersionList
from ...models.error import Error
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/php-versions",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminPhpVersionList | Error | None:
    if response.status_code == 200:
        response_200 = AdminPhpVersionList.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AdminPhpVersionList | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdminPhpVersionList | Error]:
    """The PHP-version catalog for staff (per version × product line).

     Every PHP version (including retired/eol ones kept for grandfathered sites), each with its support
    `status` and, per product line, whether it is offered to new sites (`allowed`), whether it is that
    line's default, and how many sites run it (`site_count`, effective — includes grandfathered sites).
    Each row also carries `availability` + `installed_on` — whether the worker fleet actually has that
    PHP family — and the sibling `fleet` block lists every family the fleet reports, which is the source
    for the "add a version" picker (docs/43 §3.2). Requires staff + `hosting.php.manage`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminPhpVersionList | Error]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> AdminPhpVersionList | Error | None:
    """The PHP-version catalog for staff (per version × product line).

     Every PHP version (including retired/eol ones kept for grandfathered sites), each with its support
    `status` and, per product line, whether it is offered to new sites (`allowed`), whether it is that
    line's default, and how many sites run it (`site_count`, effective — includes grandfathered sites).
    Each row also carries `availability` + `installed_on` — whether the worker fleet actually has that
    PHP family — and the sibling `fleet` block lists every family the fleet reports, which is the source
    for the "add a version" picker (docs/43 §3.2). Requires staff + `hosting.php.manage`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminPhpVersionList | Error
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdminPhpVersionList | Error]:
    """The PHP-version catalog for staff (per version × product line).

     Every PHP version (including retired/eol ones kept for grandfathered sites), each with its support
    `status` and, per product line, whether it is offered to new sites (`allowed`), whether it is that
    line's default, and how many sites run it (`site_count`, effective — includes grandfathered sites).
    Each row also carries `availability` + `installed_on` — whether the worker fleet actually has that
    PHP family — and the sibling `fleet` block lists every family the fleet reports, which is the source
    for the "add a version" picker (docs/43 §3.2). Requires staff + `hosting.php.manage`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminPhpVersionList | Error]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> AdminPhpVersionList | Error | None:
    """The PHP-version catalog for staff (per version × product line).

     Every PHP version (including retired/eol ones kept for grandfathered sites), each with its support
    `status` and, per product line, whether it is offered to new sites (`allowed`), whether it is that
    line's default, and how many sites run it (`site_count`, effective — includes grandfathered sites).
    Each row also carries `availability` + `installed_on` — whether the worker fleet actually has that
    PHP family — and the sibling `fleet` block lists every family the fleet reports, which is the source
    for the "add a version" picker (docs/43 §3.2). Requires staff + `hosting.php.manage`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminPhpVersionList | Error
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
