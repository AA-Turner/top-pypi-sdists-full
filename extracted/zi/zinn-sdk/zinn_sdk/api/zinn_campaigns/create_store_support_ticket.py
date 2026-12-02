from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.plugin_support_ticket_created import PluginSupportTicketCreated
from ...models.store_support_ticket_input import StoreSupportTicketInput
from ...types import Response


def _get_kwargs(
    *,
    body: StoreSupportTicketInput,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/store-connect/support/tickets",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PluginSupportTicketCreated | None:
    if response.status_code == 201:
        response_201 = PluginSupportTicketCreated.from_dict(response.json())

        return response_201

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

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
) -> Response[Error | PluginSupportTicketCreated]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: StoreSupportTicketInput,
) -> Response[Error | PluginSupportTicketCreated]:
    """Zinn® Order Updates files a support ticket with its store token (docs/1297 §16).

     Store token only (`Authorization: Bearer zou_…`). Files the ticket in the plugin-support desk tagged
    `product=zinn-order-updates`, exactly like `createPluginSupportTicket`; the reply address is `email`
    when given, else the member who approved the store. The ticket is tied to THIS store connection, so
    only this store lists it. `diagnostics` are kept only with `consent_diagnostics: true` (the plugin
    shows them in full first). A store that never connected uses `createPluginSupportTicket` with an
    e-mail address instead.

    Args:
        body (StoreSupportTicketInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PluginSupportTicketCreated]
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
    body: StoreSupportTicketInput,
) -> Error | PluginSupportTicketCreated | None:
    """Zinn® Order Updates files a support ticket with its store token (docs/1297 §16).

     Store token only (`Authorization: Bearer zou_…`). Files the ticket in the plugin-support desk tagged
    `product=zinn-order-updates`, exactly like `createPluginSupportTicket`; the reply address is `email`
    when given, else the member who approved the store. The ticket is tied to THIS store connection, so
    only this store lists it. `diagnostics` are kept only with `consent_diagnostics: true` (the plugin
    shows them in full first). A store that never connected uses `createPluginSupportTicket` with an
    e-mail address instead.

    Args:
        body (StoreSupportTicketInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PluginSupportTicketCreated
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: StoreSupportTicketInput,
) -> Response[Error | PluginSupportTicketCreated]:
    """Zinn® Order Updates files a support ticket with its store token (docs/1297 §16).

     Store token only (`Authorization: Bearer zou_…`). Files the ticket in the plugin-support desk tagged
    `product=zinn-order-updates`, exactly like `createPluginSupportTicket`; the reply address is `email`
    when given, else the member who approved the store. The ticket is tied to THIS store connection, so
    only this store lists it. `diagnostics` are kept only with `consent_diagnostics: true` (the plugin
    shows them in full first). A store that never connected uses `createPluginSupportTicket` with an
    e-mail address instead.

    Args:
        body (StoreSupportTicketInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PluginSupportTicketCreated]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: StoreSupportTicketInput,
) -> Error | PluginSupportTicketCreated | None:
    """Zinn® Order Updates files a support ticket with its store token (docs/1297 §16).

     Store token only (`Authorization: Bearer zou_…`). Files the ticket in the plugin-support desk tagged
    `product=zinn-order-updates`, exactly like `createPluginSupportTicket`; the reply address is `email`
    when given, else the member who approved the store. The ticket is tied to THIS store connection, so
    only this store lists it. `diagnostics` are kept only with `consent_diagnostics: true` (the plugin
    shows them in full first). A store that never connected uses `createPluginSupportTicket` with an
    e-mail address instead.

    Args:
        body (StoreSupportTicketInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PluginSupportTicketCreated
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
