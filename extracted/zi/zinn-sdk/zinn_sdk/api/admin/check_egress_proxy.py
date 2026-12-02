from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.egress_proxy import EgressProxy
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    proxy_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/egress/proxies/{proxy_id}/check".format(
            proxy_id=quote(str(proxy_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> EgressProxy | Error | None:
    if response.status_code == 200:
        response_200 = EgressProxy.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[EgressProxy | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    proxy_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[EgressProxy | Error]:
    """Probe a proxy's reachability and update its health (staff).

     Sends one real request THROUGH the proxy — the same probe the five-minute health sweep runs, so the
    button and the scheduled check can never disagree — and updates the proxy's health accordingly. A
    port that accepts a connection but refuses to forward is a failure. The list (`GET
    /v1/admin/egress/proxies`) returns enabled proxies first. Requires staff + `platform.egress.manage`.

    Args:
        proxy_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EgressProxy | Error]
    """

    kwargs = _get_kwargs(
        proxy_id=proxy_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    proxy_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> EgressProxy | Error | None:
    """Probe a proxy's reachability and update its health (staff).

     Sends one real request THROUGH the proxy — the same probe the five-minute health sweep runs, so the
    button and the scheduled check can never disagree — and updates the proxy's health accordingly. A
    port that accepts a connection but refuses to forward is a failure. The list (`GET
    /v1/admin/egress/proxies`) returns enabled proxies first. Requires staff + `platform.egress.manage`.

    Args:
        proxy_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EgressProxy | Error
    """

    return sync_detailed(
        proxy_id=proxy_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    proxy_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[EgressProxy | Error]:
    """Probe a proxy's reachability and update its health (staff).

     Sends one real request THROUGH the proxy — the same probe the five-minute health sweep runs, so the
    button and the scheduled check can never disagree — and updates the proxy's health accordingly. A
    port that accepts a connection but refuses to forward is a failure. The list (`GET
    /v1/admin/egress/proxies`) returns enabled proxies first. Requires staff + `platform.egress.manage`.

    Args:
        proxy_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EgressProxy | Error]
    """

    kwargs = _get_kwargs(
        proxy_id=proxy_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    proxy_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> EgressProxy | Error | None:
    """Probe a proxy's reachability and update its health (staff).

     Sends one real request THROUGH the proxy — the same probe the five-minute health sweep runs, so the
    button and the scheduled check can never disagree — and updates the proxy's health accordingly. A
    port that accepts a connection but refuses to forward is a failure. The list (`GET
    /v1/admin/egress/proxies`) returns enabled proxies first. Requires staff + `platform.egress.manage`.

    Args:
        proxy_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EgressProxy | Error
    """

    return (
        await asyncio_detailed(
            proxy_id=proxy_id,
            client=client,
        )
    ).parsed
