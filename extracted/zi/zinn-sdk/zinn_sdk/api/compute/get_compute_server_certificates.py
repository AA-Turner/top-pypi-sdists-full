from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.compute_server_certificates import ComputeServerCertificates
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    server_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/compute/servers/{server_id}/certificates".format(
            server_id=quote(str(server_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ComputeServerCertificates | Error | None:
    if response.status_code == 200:
        response_200 = ComputeServerCertificates.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ComputeServerCertificates | Error]:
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
) -> Response[ComputeServerCertificates | Error]:
    """The SSL certificate of every site on one of your servers.

     One line per site on the server: its certificate `state` (`issued`, `pending`, `failed`, or `none`
    when nothing has been attempted yet), the issuer `source` (`acme`, `cloudflare_origin_ca` or
    `uploaded`), whether the server presents it (`serving`), its expiry (`not_after`, `days_left`,
    `expiring_soon` within 21 days) and the failure reason of a failed attempt. Each site's line is the
    certificate its own SSL panel shows. `reason` is `null` for a managed server and `not_managed` when
    the platform does not run this server as a site host. Read only, from the platform's records (no
    call to the server). Requires `sites.view`; `404` for a server that is not the caller's.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeServerCertificates | Error]
    """

    kwargs = _get_kwargs(
        server_id=server_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> ComputeServerCertificates | Error | None:
    """The SSL certificate of every site on one of your servers.

     One line per site on the server: its certificate `state` (`issued`, `pending`, `failed`, or `none`
    when nothing has been attempted yet), the issuer `source` (`acme`, `cloudflare_origin_ca` or
    `uploaded`), whether the server presents it (`serving`), its expiry (`not_after`, `days_left`,
    `expiring_soon` within 21 days) and the failure reason of a failed attempt. Each site's line is the
    certificate its own SSL panel shows. `reason` is `null` for a managed server and `not_managed` when
    the platform does not run this server as a site host. Read only, from the platform's records (no
    call to the server). Requires `sites.view`; `404` for a server that is not the caller's.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeServerCertificates | Error
    """

    return sync_detailed(
        server_id=server_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[ComputeServerCertificates | Error]:
    """The SSL certificate of every site on one of your servers.

     One line per site on the server: its certificate `state` (`issued`, `pending`, `failed`, or `none`
    when nothing has been attempted yet), the issuer `source` (`acme`, `cloudflare_origin_ca` or
    `uploaded`), whether the server presents it (`serving`), its expiry (`not_after`, `days_left`,
    `expiring_soon` within 21 days) and the failure reason of a failed attempt. Each site's line is the
    certificate its own SSL panel shows. `reason` is `null` for a managed server and `not_managed` when
    the platform does not run this server as a site host. Read only, from the platform's records (no
    call to the server). Requires `sites.view`; `404` for a server that is not the caller's.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeServerCertificates | Error]
    """

    kwargs = _get_kwargs(
        server_id=server_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> ComputeServerCertificates | Error | None:
    """The SSL certificate of every site on one of your servers.

     One line per site on the server: its certificate `state` (`issued`, `pending`, `failed`, or `none`
    when nothing has been attempted yet), the issuer `source` (`acme`, `cloudflare_origin_ca` or
    `uploaded`), whether the server presents it (`serving`), its expiry (`not_after`, `days_left`,
    `expiring_soon` within 21 days) and the failure reason of a failed attempt. Each site's line is the
    certificate its own SSL panel shows. `reason` is `null` for a managed server and `not_managed` when
    the platform does not run this server as a site host. Read only, from the platform's records (no
    call to the server). Requires `sites.view`; `404` for a server that is not the caller's.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeServerCertificates | Error
    """

    return (
        await asyncio_detailed(
            server_id=server_id,
            client=client,
        )
    ).parsed
