from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.connect_container_cloudflare_body import ConnectContainerCloudflareBody
from ...models.connect_container_cloudflare_response_200 import ConnectContainerCloudflareResponse200
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    app_id: UUID,
    *,
    body: ConnectContainerCloudflareBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/containers/{app_id}/cloudflare/connect".format(
            app_id=quote(str(app_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ConnectContainerCloudflareResponse200 | Error | None:
    if response.status_code == 200:
        response_200 = ConnectContainerCloudflareResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = Error.from_dict(response.json())

        return response_400

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 402:
        response_402 = Error.from_dict(response.json())

        return response_402

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

    if response.status_code == 502:
        response_502 = Error.from_dict(response.json())

        return response_502

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ConnectContainerCloudflareResponse200 | Error]:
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
    body: ConnectContainerCloudflareBody,
) -> Response[ConnectContainerCloudflareResponse200 | Error]:
    """Point a hostname on the customer's Cloudflare zone at this app.

     ZDQ-06b. Gated on `hosting.deploy.manage`. Writes `CNAME <hostname> -> domain_target` DNS-only on
    the customer's zone and adds the hostname to the app's domains (which issues its certificate). A
    pasted token is used for this request only and never stored; `connection_id` uses a connected
    account instead (needs `connections.manage` too; an account that cannot be used answers `404
    CLOUDFLARE_CONNECTION`). Refuses a hostname outside the zone (`OUTSIDE_ZONE`), an existing
    A/AAAA/CNAME that points elsewhere unless `replace` (`409 RECORD_EXISTS`), and, with `proxied`, a
    zone whose SSL/TLS mode is off or flexible (`CLOUDFLARE_SSL_MODE`). `proxy_after_certificate` true =
    switch the Cloudflare proxy on once the certificate is issued. The free plan answers 402. A repeat
    call is a no-op.

    Args:
        app_id (UUID):
        body (ConnectContainerCloudflareBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ConnectContainerCloudflareResponse200 | Error]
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
    body: ConnectContainerCloudflareBody,
) -> ConnectContainerCloudflareResponse200 | Error | None:
    """Point a hostname on the customer's Cloudflare zone at this app.

     ZDQ-06b. Gated on `hosting.deploy.manage`. Writes `CNAME <hostname> -> domain_target` DNS-only on
    the customer's zone and adds the hostname to the app's domains (which issues its certificate). A
    pasted token is used for this request only and never stored; `connection_id` uses a connected
    account instead (needs `connections.manage` too; an account that cannot be used answers `404
    CLOUDFLARE_CONNECTION`). Refuses a hostname outside the zone (`OUTSIDE_ZONE`), an existing
    A/AAAA/CNAME that points elsewhere unless `replace` (`409 RECORD_EXISTS`), and, with `proxied`, a
    zone whose SSL/TLS mode is off or flexible (`CLOUDFLARE_SSL_MODE`). `proxy_after_certificate` true =
    switch the Cloudflare proxy on once the certificate is issued. The free plan answers 402. A repeat
    call is a no-op.

    Args:
        app_id (UUID):
        body (ConnectContainerCloudflareBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ConnectContainerCloudflareResponse200 | Error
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
    body: ConnectContainerCloudflareBody,
) -> Response[ConnectContainerCloudflareResponse200 | Error]:
    """Point a hostname on the customer's Cloudflare zone at this app.

     ZDQ-06b. Gated on `hosting.deploy.manage`. Writes `CNAME <hostname> -> domain_target` DNS-only on
    the customer's zone and adds the hostname to the app's domains (which issues its certificate). A
    pasted token is used for this request only and never stored; `connection_id` uses a connected
    account instead (needs `connections.manage` too; an account that cannot be used answers `404
    CLOUDFLARE_CONNECTION`). Refuses a hostname outside the zone (`OUTSIDE_ZONE`), an existing
    A/AAAA/CNAME that points elsewhere unless `replace` (`409 RECORD_EXISTS`), and, with `proxied`, a
    zone whose SSL/TLS mode is off or flexible (`CLOUDFLARE_SSL_MODE`). `proxy_after_certificate` true =
    switch the Cloudflare proxy on once the certificate is issued. The free plan answers 402. A repeat
    call is a no-op.

    Args:
        app_id (UUID):
        body (ConnectContainerCloudflareBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ConnectContainerCloudflareResponse200 | Error]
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
    body: ConnectContainerCloudflareBody,
) -> ConnectContainerCloudflareResponse200 | Error | None:
    """Point a hostname on the customer's Cloudflare zone at this app.

     ZDQ-06b. Gated on `hosting.deploy.manage`. Writes `CNAME <hostname> -> domain_target` DNS-only on
    the customer's zone and adds the hostname to the app's domains (which issues its certificate). A
    pasted token is used for this request only and never stored; `connection_id` uses a connected
    account instead (needs `connections.manage` too; an account that cannot be used answers `404
    CLOUDFLARE_CONNECTION`). Refuses a hostname outside the zone (`OUTSIDE_ZONE`), an existing
    A/AAAA/CNAME that points elsewhere unless `replace` (`409 RECORD_EXISTS`), and, with `proxied`, a
    zone whose SSL/TLS mode is off or flexible (`CLOUDFLARE_SSL_MODE`). `proxy_after_certificate` true =
    switch the Cloudflare proxy on once the certificate is issued. The free plan answers 402. A repeat
    call is a no-op.

    Args:
        app_id (UUID):
        body (ConnectContainerCloudflareBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ConnectContainerCloudflareResponse200 | Error
    """

    return (
        await asyncio_detailed(
            app_id=app_id,
            client=client,
            body=body,
        )
    ).parsed
