from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_php_version import AdminPhpVersion
from ...models.admin_php_version_create import AdminPhpVersionCreate
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    *,
    body: AdminPhpVersionCreate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/php-versions",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminPhpVersion | Error | None:
    if response.status_code == 201:
        response_201 = AdminPhpVersion.from_dict(response.json())

        return response_201

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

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
) -> Response[AdminPhpVersion | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AdminPhpVersionCreate,
) -> Response[AdminPhpVersion | Error]:
    """Add a PHP version to the catalog (staff, audit-logged).

     Adds a new PHP version family (e.g. `8.5`) and its per-product-line offerings. Each listed line's
    `allowed` defaults to true; at most one version is a line's default (setting `is_default` demotes
    the previous one and forces `allowed`). Emits `php_version.available` for every line it becomes
    offerable on. A version that already exists is a `409`. Requires staff + `hosting.php.manage`.

    **This records availability — it does not install anything** (docs/43 §3.2). The family is validated
    against the handlers the worker fleet reports: a family no host has is a `422` on the `version`
    field naming what *is* installed. When the fleet has reported nothing at all (`fleet.known` false on
    the list response) there is nothing to validate against and the add is accepted with `availability:
    unknown`.

    Args:
        body (AdminPhpVersionCreate): Add a PHP version family and its per-line offerings.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminPhpVersion | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: AdminPhpVersionCreate,
) -> AdminPhpVersion | Error | None:
    """Add a PHP version to the catalog (staff, audit-logged).

     Adds a new PHP version family (e.g. `8.5`) and its per-product-line offerings. Each listed line's
    `allowed` defaults to true; at most one version is a line's default (setting `is_default` demotes
    the previous one and forces `allowed`). Emits `php_version.available` for every line it becomes
    offerable on. A version that already exists is a `409`. Requires staff + `hosting.php.manage`.

    **This records availability — it does not install anything** (docs/43 §3.2). The family is validated
    against the handlers the worker fleet reports: a family no host has is a `422` on the `version`
    field naming what *is* installed. When the fleet has reported nothing at all (`fleet.known` false on
    the list response) there is nothing to validate against and the add is accepted with `availability:
    unknown`.

    Args:
        body (AdminPhpVersionCreate): Add a PHP version family and its per-line offerings.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminPhpVersion | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AdminPhpVersionCreate,
) -> Response[AdminPhpVersion | Error]:
    """Add a PHP version to the catalog (staff, audit-logged).

     Adds a new PHP version family (e.g. `8.5`) and its per-product-line offerings. Each listed line's
    `allowed` defaults to true; at most one version is a line's default (setting `is_default` demotes
    the previous one and forces `allowed`). Emits `php_version.available` for every line it becomes
    offerable on. A version that already exists is a `409`. Requires staff + `hosting.php.manage`.

    **This records availability — it does not install anything** (docs/43 §3.2). The family is validated
    against the handlers the worker fleet reports: a family no host has is a `422` on the `version`
    field naming what *is* installed. When the fleet has reported nothing at all (`fleet.known` false on
    the list response) there is nothing to validate against and the add is accepted with `availability:
    unknown`.

    Args:
        body (AdminPhpVersionCreate): Add a PHP version family and its per-line offerings.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminPhpVersion | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: AdminPhpVersionCreate,
) -> AdminPhpVersion | Error | None:
    """Add a PHP version to the catalog (staff, audit-logged).

     Adds a new PHP version family (e.g. `8.5`) and its per-product-line offerings. Each listed line's
    `allowed` defaults to true; at most one version is a line's default (setting `is_default` demotes
    the previous one and forces `allowed`). Emits `php_version.available` for every line it becomes
    offerable on. A version that already exists is a `409`. Requires staff + `hosting.php.manage`.

    **This records availability — it does not install anything** (docs/43 §3.2). The family is validated
    against the handlers the worker fleet reports: a family no host has is a `422` on the `version`
    field naming what *is* installed. When the fleet has reported nothing at all (`fleet.known` false on
    the list response) there is nothing to validate against and the add is accepted with `availability:
    unknown`.

    Args:
        body (AdminPhpVersionCreate): Add a PHP version family and its per-line offerings.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminPhpVersion | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
