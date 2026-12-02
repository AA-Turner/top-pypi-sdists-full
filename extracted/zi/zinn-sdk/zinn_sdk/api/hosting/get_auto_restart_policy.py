from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.auto_restart_policy import AutoRestartPolicy
from ...models.error import Error
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/service-health/policy",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AutoRestartPolicy | Error | None:
    if response.status_code == 200:
        response_200 = AutoRestartPolicy.from_dict(response.json())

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
) -> Response[AutoRestartPolicy | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,
) -> Response[AutoRestartPolicy | Error]:
    """The auto-restart budget, as it stands.

     **Staff only** (`sites.restart`). `maxRestarts` per `windowMinutes`, per service per site. The
    shipped defaults are 3 in 30 minutes, and they are **derived from the constants the sweep itself
    reads**, so the number on this screen and the number the guard enforces cannot drift apart.

    `enabled: false` stops the platform *acting*; it never stops it *looking*. Crashed services still
    appear on the overview — an operator turning this off wants us to keep our hands off their boxes,
    not to stop being told.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AutoRestartPolicy | Error]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient,
) -> AutoRestartPolicy | Error | None:
    """The auto-restart budget, as it stands.

     **Staff only** (`sites.restart`). `maxRestarts` per `windowMinutes`, per service per site. The
    shipped defaults are 3 in 30 minutes, and they are **derived from the constants the sweep itself
    reads**, so the number on this screen and the number the guard enforces cannot drift apart.

    `enabled: false` stops the platform *acting*; it never stops it *looking*. Crashed services still
    appear on the overview — an operator turning this off wants us to keep our hands off their boxes,
    not to stop being told.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AutoRestartPolicy | Error
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
) -> Response[AutoRestartPolicy | Error]:
    """The auto-restart budget, as it stands.

     **Staff only** (`sites.restart`). `maxRestarts` per `windowMinutes`, per service per site. The
    shipped defaults are 3 in 30 minutes, and they are **derived from the constants the sweep itself
    reads**, so the number on this screen and the number the guard enforces cannot drift apart.

    `enabled: false` stops the platform *acting*; it never stops it *looking*. Crashed services still
    appear on the overview — an operator turning this off wants us to keep our hands off their boxes,
    not to stop being told.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AutoRestartPolicy | Error]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient,
) -> AutoRestartPolicy | Error | None:
    """The auto-restart budget, as it stands.

     **Staff only** (`sites.restart`). `maxRestarts` per `windowMinutes`, per service per site. The
    shipped defaults are 3 in 30 minutes, and they are **derived from the constants the sweep itself
    reads**, so the number on this screen and the number the guard enforces cannot drift apart.

    `enabled: false` stops the platform *acting*; it never stops it *looking*. Crashed services still
    appear on the overview — an operator turning this off wants us to keep our hands off their boxes,
    not to stop being told.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AutoRestartPolicy | Error
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
