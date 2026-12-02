from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.connection_provider_list import ConnectionProviderList
from ...models.error import Error
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/connections/providers",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ConnectionProviderList | Error | None:
    if response.status_code == 200:
        response_200 = ConnectionProviderList.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ConnectionProviderList | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[ConnectionProviderList | Error]:
    """Every provider a customer can connect, with its form and its checklist.

     The **catalogue**: for each connectable provider, which credential fields it takes (and which of
    them are secret), and which permissions we will test it for.

    Served as an endpoint rather than baked into each client because the six BYO DNS vendors take
    credentials of one, two and five fields — ClouDNS needs `auth_id` and `auth_password`, Azure needs
    five — and hardcoding those in a client duplicates the driver's own `required_settings` across the
    wire, where the two copies are free to drift apart. Every field name here is read off the driver
    class itself, so a vendor that gains a required setting changes this response and cannot be
    connected with a bundle it will refuse.

    `shapes` is a list of **alternative** credential forms; a client renders the first and offers the
    rest. Cloudflare is the live case: a scoped API token, or the account email plus its Global API Key.

    `permissions` is empty when we have no permission model for that provider. ⛔ Render that as "we
    cannot test this provider's permissions" — **never** as a satisfied (empty) checklist, which is a
    different and wrong claim. Requires authentication only; it describes what *can* be connected, not
    what anyone has connected.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ConnectionProviderList | Error]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> ConnectionProviderList | Error | None:
    """Every provider a customer can connect, with its form and its checklist.

     The **catalogue**: for each connectable provider, which credential fields it takes (and which of
    them are secret), and which permissions we will test it for.

    Served as an endpoint rather than baked into each client because the six BYO DNS vendors take
    credentials of one, two and five fields — ClouDNS needs `auth_id` and `auth_password`, Azure needs
    five — and hardcoding those in a client duplicates the driver's own `required_settings` across the
    wire, where the two copies are free to drift apart. Every field name here is read off the driver
    class itself, so a vendor that gains a required setting changes this response and cannot be
    connected with a bundle it will refuse.

    `shapes` is a list of **alternative** credential forms; a client renders the first and offers the
    rest. Cloudflare is the live case: a scoped API token, or the account email plus its Global API Key.

    `permissions` is empty when we have no permission model for that provider. ⛔ Render that as "we
    cannot test this provider's permissions" — **never** as a satisfied (empty) checklist, which is a
    different and wrong claim. Requires authentication only; it describes what *can* be connected, not
    what anyone has connected.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ConnectionProviderList | Error
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[ConnectionProviderList | Error]:
    """Every provider a customer can connect, with its form and its checklist.

     The **catalogue**: for each connectable provider, which credential fields it takes (and which of
    them are secret), and which permissions we will test it for.

    Served as an endpoint rather than baked into each client because the six BYO DNS vendors take
    credentials of one, two and five fields — ClouDNS needs `auth_id` and `auth_password`, Azure needs
    five — and hardcoding those in a client duplicates the driver's own `required_settings` across the
    wire, where the two copies are free to drift apart. Every field name here is read off the driver
    class itself, so a vendor that gains a required setting changes this response and cannot be
    connected with a bundle it will refuse.

    `shapes` is a list of **alternative** credential forms; a client renders the first and offers the
    rest. Cloudflare is the live case: a scoped API token, or the account email plus its Global API Key.

    `permissions` is empty when we have no permission model for that provider. ⛔ Render that as "we
    cannot test this provider's permissions" — **never** as a satisfied (empty) checklist, which is a
    different and wrong claim. Requires authentication only; it describes what *can* be connected, not
    what anyone has connected.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ConnectionProviderList | Error]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> ConnectionProviderList | Error | None:
    """Every provider a customer can connect, with its form and its checklist.

     The **catalogue**: for each connectable provider, which credential fields it takes (and which of
    them are secret), and which permissions we will test it for.

    Served as an endpoint rather than baked into each client because the six BYO DNS vendors take
    credentials of one, two and five fields — ClouDNS needs `auth_id` and `auth_password`, Azure needs
    five — and hardcoding those in a client duplicates the driver's own `required_settings` across the
    wire, where the two copies are free to drift apart. Every field name here is read off the driver
    class itself, so a vendor that gains a required setting changes this response and cannot be
    connected with a bundle it will refuse.

    `shapes` is a list of **alternative** credential forms; a client renders the first and offers the
    rest. Cloudflare is the live case: a scoped API token, or the account email plus its Global API Key.

    `permissions` is empty when we have no permission model for that provider. ⛔ Render that as "we
    cannot test this provider's permissions" — **never** as a satisfied (empty) checklist, which is a
    different and wrong claim. Requires authentication only; it describes what *can* be connected, not
    what anyone has connected.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ConnectionProviderList | Error
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
