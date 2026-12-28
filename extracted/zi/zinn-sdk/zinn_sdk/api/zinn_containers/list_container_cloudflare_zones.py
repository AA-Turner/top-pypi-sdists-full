from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_container_cloudflare_zones_body import ListContainerCloudflareZonesBody
from ...models.list_container_cloudflare_zones_response_200 import ListContainerCloudflareZonesResponse200
from ...types import Response


def _get_kwargs(
    app_id: UUID,
    *,
    body: ListContainerCloudflareZonesBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/containers/{app_id}/cloudflare/zones".format(
            app_id=quote(str(app_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListContainerCloudflareZonesResponse200 | None:
    if response.status_code == 200:
        response_200 = ListContainerCloudflareZonesResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = Error.from_dict(response.json())

        return response_400

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 502:
        response_502 = Error.from_dict(response.json())

        return response_502

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ListContainerCloudflareZonesResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ListContainerCloudflareZonesBody,
) -> Response[Error | ListContainerCloudflareZonesResponse200]:
    """List the Cloudflare zones a customer's API token reaches.

     ZDQ-06b. Gated on `hosting.deploy.manage`. The customer's own Cloudflare API token (Zone Read + DNS
    Edit) is sent in the body, used for this request only and never stored, logged or echoed. Or send
    `connection_id` for a Cloudflare account the organization already connected (needs
    `connections.manage` too). Active zones first.

    Args:
        app_id (UUID):
        body (ListContainerCloudflareZonesBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListContainerCloudflareZonesResponse200]
    """

    kwargs = _get_kwargs(
        app_id=app_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ListContainerCloudflareZonesBody,
) -> Error | ListContainerCloudflareZonesResponse200 | None:
    """List the Cloudflare zones a customer's API token reaches.

     ZDQ-06b. Gated on `hosting.deploy.manage`. The customer's own Cloudflare API token (Zone Read + DNS
    Edit) is sent in the body, used for this request only and never stored, logged or echoed. Or send
    `connection_id` for a Cloudflare account the organization already connected (needs
    `connections.manage` too). Active zones first.

    Args:
        app_id (UUID):
        body (ListContainerCloudflareZonesBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListContainerCloudflareZonesResponse200
    """

    return sync_detailed(
        app_id=app_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ListContainerCloudflareZonesBody,
) -> Response[Error | ListContainerCloudflareZonesResponse200]:
    """List the Cloudflare zones a customer's API token reaches.

     ZDQ-06b. Gated on `hosting.deploy.manage`. The customer's own Cloudflare API token (Zone Read + DNS
    Edit) is sent in the body, used for this request only and never stored, logged or echoed. Or send
    `connection_id` for a Cloudflare account the organization already connected (needs
    `connections.manage` too). Active zones first.

    Args:
        app_id (UUID):
        body (ListContainerCloudflareZonesBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListContainerCloudflareZonesResponse200]
    """

    kwargs = _get_kwargs(
        app_id=app_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ListContainerCloudflareZonesBody,
) -> Error | ListContainerCloudflareZonesResponse200 | None:
    """List the Cloudflare zones a customer's API token reaches.

     ZDQ-06b. Gated on `hosting.deploy.manage`. The customer's own Cloudflare API token (Zone Read + DNS
    Edit) is sent in the body, used for this request only and never stored, logged or echoed. Or send
    `connection_id` for a Cloudflare account the organization already connected (needs
    `connections.manage` too). Active zones first.

    Args:
        app_id (UUID):
        body (ListContainerCloudflareZonesBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListContainerCloudflareZonesResponse200
    """

    return (
        await asyncio_detailed(
            app_id=app_id,
            client=client,
            body=body,
        )
    ).parsed
