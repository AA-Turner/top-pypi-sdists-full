from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.compute_server_php import ComputeServerPhp
from ...models.compute_server_php_default_update import ComputeServerPhpDefaultUpdate
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    server_id: UUID,
    *,
    body: ComputeServerPhpDefaultUpdate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/compute/servers/{server_id}/php".format(
            server_id=quote(str(server_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ComputeServerPhp | Error | None:
    if response.status_code == 200:
        response_200 = ComputeServerPhp.from_dict(response.json())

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ComputeServerPhp | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ComputeServerPhpDefaultUpdate,
) -> Response[ComputeServerPhp | Error]:
    """Set the PHP version a new site on one of your servers starts on.

     CP-G6. Sets the server's own default for NEW sites (`default`, e.g. `8.4`); an empty string returns
    it to the product line's default. The server is asked, live, which PHP builds it has: a version it
    lacks or the line does not sell is refused (`422`), and a server that does not answer is a `503`
    (nothing changed). Existing sites never move; each keeps its own PHP version. Requires
    `hosting.php.manage`; `404` for a server that is not the caller's. Audited as
    `compute.server.php_default`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ComputeServerPhpDefaultUpdate): CP-G6. The PHP version a new site on the server
            starts on.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeServerPhp | Error]
    """

    kwargs = _get_kwargs(
        server_id=server_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ComputeServerPhpDefaultUpdate,
) -> ComputeServerPhp | Error | None:
    """Set the PHP version a new site on one of your servers starts on.

     CP-G6. Sets the server's own default for NEW sites (`default`, e.g. `8.4`); an empty string returns
    it to the product line's default. The server is asked, live, which PHP builds it has: a version it
    lacks or the line does not sell is refused (`422`), and a server that does not answer is a `503`
    (nothing changed). Existing sites never move; each keeps its own PHP version. Requires
    `hosting.php.manage`; `404` for a server that is not the caller's. Audited as
    `compute.server.php_default`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ComputeServerPhpDefaultUpdate): CP-G6. The PHP version a new site on the server
            starts on.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeServerPhp | Error
    """

    return sync_detailed(
        server_id=server_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ComputeServerPhpDefaultUpdate,
) -> Response[ComputeServerPhp | Error]:
    """Set the PHP version a new site on one of your servers starts on.

     CP-G6. Sets the server's own default for NEW sites (`default`, e.g. `8.4`); an empty string returns
    it to the product line's default. The server is asked, live, which PHP builds it has: a version it
    lacks or the line does not sell is refused (`422`), and a server that does not answer is a `503`
    (nothing changed). Existing sites never move; each keeps its own PHP version. Requires
    `hosting.php.manage`; `404` for a server that is not the caller's. Audited as
    `compute.server.php_default`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ComputeServerPhpDefaultUpdate): CP-G6. The PHP version a new site on the server
            starts on.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeServerPhp | Error]
    """

    kwargs = _get_kwargs(
        server_id=server_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ComputeServerPhpDefaultUpdate,
) -> ComputeServerPhp | Error | None:
    """Set the PHP version a new site on one of your servers starts on.

     CP-G6. Sets the server's own default for NEW sites (`default`, e.g. `8.4`); an empty string returns
    it to the product line's default. The server is asked, live, which PHP builds it has: a version it
    lacks or the line does not sell is refused (`422`), and a server that does not answer is a `503`
    (nothing changed). Existing sites never move; each keeps its own PHP version. Requires
    `hosting.php.manage`; `404` for a server that is not the caller's. Audited as
    `compute.server.php_default`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ComputeServerPhpDefaultUpdate): CP-G6. The PHP version a new site on the server
            starts on.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeServerPhp | Error
    """

    return (
        await asyncio_detailed(
            server_id=server_id,
            client=client,
            body=body,
        )
    ).parsed
