from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.connect_panel_request import ConnectPanelRequest
from ...models.error import Error
from ...models.panel_connection import PanelConnection
from ...types import Response


def _get_kwargs(
    *,
    body: ConnectPanelRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/panels/connections",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PanelConnection | None:
    if response.status_code == 201:
        response_201 = PanelConnection.from_dict(response.json())

        return response_201

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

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
) -> Response[Error | PanelConnection]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ConnectPanelRequest,
) -> Response[Error | PanelConnection]:
    """Connect a running Plesk panel so it can be managed from here.

     The credential is stored in Vault and **never** in a row. Supply either an API key (preferred — it
    can be revoked in Plesk without changing the administrator password) or the administrator login and
    password.

    ⭐ **The panel is probed before the connection is kept.** A panel that cannot be reached, or whose
    credential is refused, is rejected while the customer still has their Plesk tab open and can fix it
    — rather than failing later, when nobody remembers what they typed.

    ⛔ `422` distinguishes *we could not reach it* from *it refused our credential*. Those send the
    customer to their firewall and to their password respectively, and merging them makes people change
    a password that was working. Requires `connections.manage`.

    Args:
        body (ConnectPanelRequest): ⛔ Either `api_key`, or `username` **and** `password`. An API
            key is preferred: it is scoped and can be revoked inside Plesk without changing the
            administrator's password, which the customer uses for everything else.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PanelConnection]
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
    body: ConnectPanelRequest,
) -> Error | PanelConnection | None:
    """Connect a running Plesk panel so it can be managed from here.

     The credential is stored in Vault and **never** in a row. Supply either an API key (preferred — it
    can be revoked in Plesk without changing the administrator password) or the administrator login and
    password.

    ⭐ **The panel is probed before the connection is kept.** A panel that cannot be reached, or whose
    credential is refused, is rejected while the customer still has their Plesk tab open and can fix it
    — rather than failing later, when nobody remembers what they typed.

    ⛔ `422` distinguishes *we could not reach it* from *it refused our credential*. Those send the
    customer to their firewall and to their password respectively, and merging them makes people change
    a password that was working. Requires `connections.manage`.

    Args:
        body (ConnectPanelRequest): ⛔ Either `api_key`, or `username` **and** `password`. An API
            key is preferred: it is scoped and can be revoked inside Plesk without changing the
            administrator's password, which the customer uses for everything else.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PanelConnection
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ConnectPanelRequest,
) -> Response[Error | PanelConnection]:
    """Connect a running Plesk panel so it can be managed from here.

     The credential is stored in Vault and **never** in a row. Supply either an API key (preferred — it
    can be revoked in Plesk without changing the administrator password) or the administrator login and
    password.

    ⭐ **The panel is probed before the connection is kept.** A panel that cannot be reached, or whose
    credential is refused, is rejected while the customer still has their Plesk tab open and can fix it
    — rather than failing later, when nobody remembers what they typed.

    ⛔ `422` distinguishes *we could not reach it* from *it refused our credential*. Those send the
    customer to their firewall and to their password respectively, and merging them makes people change
    a password that was working. Requires `connections.manage`.

    Args:
        body (ConnectPanelRequest): ⛔ Either `api_key`, or `username` **and** `password`. An API
            key is preferred: it is scoped and can be revoked inside Plesk without changing the
            administrator's password, which the customer uses for everything else.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PanelConnection]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: ConnectPanelRequest,
) -> Error | PanelConnection | None:
    """Connect a running Plesk panel so it can be managed from here.

     The credential is stored in Vault and **never** in a row. Supply either an API key (preferred — it
    can be revoked in Plesk without changing the administrator password) or the administrator login and
    password.

    ⭐ **The panel is probed before the connection is kept.** A panel that cannot be reached, or whose
    credential is refused, is rejected while the customer still has their Plesk tab open and can fix it
    — rather than failing later, when nobody remembers what they typed.

    ⛔ `422` distinguishes *we could not reach it* from *it refused our credential*. Those send the
    customer to their firewall and to their password respectively, and merging them makes people change
    a password that was working. Requires `connections.manage`.

    Args:
        body (ConnectPanelRequest): ⛔ Either `api_key`, or `username` **and** `password`. An API
            key is preferred: it is scoped and can be revoked inside Plesk without changing the
            administrator's password, which the customer uses for everything else.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PanelConnection
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
