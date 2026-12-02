from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.service_health_overview import ServiceHealthOverview
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/service-health",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ServiceHealthOverview | None:
    if response.status_code == 200:
        response_200 = ServiceHealthOverview.from_dict(response.json())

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
) -> Response[Error | ServiceHealthOverview]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,
) -> Response[Error | ServiceHealthOverview]:
    """Sites with a crashed service, and the ones auto-restart has given up on.

     **Staff only** (`sites.restart`). The estate-wide view behind the per-site panel: which sites are
    currently carrying a crashed service, and — separately — which have exhausted the loop guard's
    budget and are therefore **no longer being restarted**.

    The second list is the one that matters and it is why this endpoint exists. A guard that silently
    stopped acting would make a site nobody is fixing look exactly like a site that never needed
    anything, so `suppressed` states how many attempts were refused, per site per service, inside the
    current window.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ServiceHealthOverview]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient,
) -> Error | ServiceHealthOverview | None:
    """Sites with a crashed service, and the ones auto-restart has given up on.

     **Staff only** (`sites.restart`). The estate-wide view behind the per-site panel: which sites are
    currently carrying a crashed service, and — separately — which have exhausted the loop guard's
    budget and are therefore **no longer being restarted**.

    The second list is the one that matters and it is why this endpoint exists. A guard that silently
    stopped acting would make a site nobody is fixing look exactly like a site that never needed
    anything, so `suppressed` states how many attempts were refused, per site per service, inside the
    current window.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ServiceHealthOverview
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
) -> Response[Error | ServiceHealthOverview]:
    """Sites with a crashed service, and the ones auto-restart has given up on.

     **Staff only** (`sites.restart`). The estate-wide view behind the per-site panel: which sites are
    currently carrying a crashed service, and — separately — which have exhausted the loop guard's
    budget and are therefore **no longer being restarted**.

    The second list is the one that matters and it is why this endpoint exists. A guard that silently
    stopped acting would make a site nobody is fixing look exactly like a site that never needed
    anything, so `suppressed` states how many attempts were refused, per site per service, inside the
    current window.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ServiceHealthOverview]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient,
) -> Error | ServiceHealthOverview | None:
    """Sites with a crashed service, and the ones auto-restart has given up on.

     **Staff only** (`sites.restart`). The estate-wide view behind the per-site panel: which sites are
    currently carrying a crashed service, and — separately — which have exhausted the loop guard's
    budget and are therefore **no longer being restarted**.

    The second list is the one that matters and it is why this endpoint exists. A guard that silently
    stopped acting would make a site nobody is fixing look exactly like a site that never needed
    anything, so `suppressed` states how many attempts were refused, per site per service, inside the
    current window.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ServiceHealthOverview
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
