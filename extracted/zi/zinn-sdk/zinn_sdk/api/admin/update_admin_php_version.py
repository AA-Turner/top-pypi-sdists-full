from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_php_version import AdminPhpVersion
from ...models.admin_php_version_update import AdminPhpVersionUpdate
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    version: str,
    *,
    body: AdminPhpVersionUpdate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/admin/php-versions/{version}".format(
            version=quote(str(version), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminPhpVersion | Error | None:
    if response.status_code == 200:
        response_200 = AdminPhpVersion.from_dict(response.json())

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
    version: str,
    *,
    client: AuthenticatedClient | Client,
    body: AdminPhpVersionUpdate,
) -> Response[AdminPhpVersion | Error]:
    """Change a PHP version's status or per-line offerings (staff, audit-logged).

     Updates a version's support `status` and/or its per-product-line `allowed` / `is_default` toggles.
    Setting `is_default` on a line demotes that line's previous default and forces `allowed`; hiding a
    version (`allowed` false) clears its default. Emits `php_version.available` for lines newly offered
    and `php_version.deprecated` for lines newly hidden. An empty body is a no-op. Requires staff +
    `hosting.php.manage`. A change that moves new sites off the policy default (the newest offered
    version) needs a `reason`, else `409`; `hold: true` makes it a temporary hold that notifies nobody.

    Args:
        version (str):
        body (AdminPhpVersionUpdate): Change a version's status and/or its per-line offerings. All
            fields optional.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminPhpVersion | Error]
    """

    kwargs = _get_kwargs(
        version=version,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    version: str,
    *,
    client: AuthenticatedClient | Client,
    body: AdminPhpVersionUpdate,
) -> AdminPhpVersion | Error | None:
    """Change a PHP version's status or per-line offerings (staff, audit-logged).

     Updates a version's support `status` and/or its per-product-line `allowed` / `is_default` toggles.
    Setting `is_default` on a line demotes that line's previous default and forces `allowed`; hiding a
    version (`allowed` false) clears its default. Emits `php_version.available` for lines newly offered
    and `php_version.deprecated` for lines newly hidden. An empty body is a no-op. Requires staff +
    `hosting.php.manage`. A change that moves new sites off the policy default (the newest offered
    version) needs a `reason`, else `409`; `hold: true` makes it a temporary hold that notifies nobody.

    Args:
        version (str):
        body (AdminPhpVersionUpdate): Change a version's status and/or its per-line offerings. All
            fields optional.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminPhpVersion | Error
    """

    return sync_detailed(
        version=version,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    version: str,
    *,
    client: AuthenticatedClient | Client,
    body: AdminPhpVersionUpdate,
) -> Response[AdminPhpVersion | Error]:
    """Change a PHP version's status or per-line offerings (staff, audit-logged).

     Updates a version's support `status` and/or its per-product-line `allowed` / `is_default` toggles.
    Setting `is_default` on a line demotes that line's previous default and forces `allowed`; hiding a
    version (`allowed` false) clears its default. Emits `php_version.available` for lines newly offered
    and `php_version.deprecated` for lines newly hidden. An empty body is a no-op. Requires staff +
    `hosting.php.manage`. A change that moves new sites off the policy default (the newest offered
    version) needs a `reason`, else `409`; `hold: true` makes it a temporary hold that notifies nobody.

    Args:
        version (str):
        body (AdminPhpVersionUpdate): Change a version's status and/or its per-line offerings. All
            fields optional.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminPhpVersion | Error]
    """

    kwargs = _get_kwargs(
        version=version,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    version: str,
    *,
    client: AuthenticatedClient | Client,
    body: AdminPhpVersionUpdate,
) -> AdminPhpVersion | Error | None:
    """Change a PHP version's status or per-line offerings (staff, audit-logged).

     Updates a version's support `status` and/or its per-product-line `allowed` / `is_default` toggles.
    Setting `is_default` on a line demotes that line's previous default and forces `allowed`; hiding a
    version (`allowed` false) clears its default. Emits `php_version.available` for lines newly offered
    and `php_version.deprecated` for lines newly hidden. An empty body is a no-op. Requires staff +
    `hosting.php.manage`. A change that moves new sites off the policy default (the newest offered
    version) needs a `reason`, else `409`; `hold: true` makes it a temporary hold that notifies nobody.

    Args:
        version (str):
        body (AdminPhpVersionUpdate): Change a version's status and/or its per-line offerings. All
            fields optional.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminPhpVersion | Error
    """

    return (
        await asyncio_detailed(
            version=version,
            client=client,
            body=body,
        )
    ).parsed
