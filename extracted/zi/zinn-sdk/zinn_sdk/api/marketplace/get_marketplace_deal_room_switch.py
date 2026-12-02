from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.get_marketplace_deal_room_switch_response_200 import GetMarketplaceDealRoomSwitchResponse200
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/marketplace/deal-room-switch",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | GetMarketplaceDealRoomSwitchResponse200 | None:
    if response.status_code == 200:
        response_200 = GetMarketplaceDealRoomSwitchResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | GetMarketplaceDealRoomSwitchResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | GetMarketplaceDealRoomSwitchResponse200]:
    """The deal-room switch (NDA per listing, identity hidden until signed) — staff.

     s1014 L69 (docs/1068 §6). `policies` counts listings whose seller asks for an NDA; `signatures`
    counts NDAs signed. Turning it on sends nothing to anybody: a seller opts a listing in, a buyer
    chooses to sign. marketplace.view or marketplace.manage.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetMarketplaceDealRoomSwitchResponse200]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | GetMarketplaceDealRoomSwitchResponse200 | None:
    """The deal-room switch (NDA per listing, identity hidden until signed) — staff.

     s1014 L69 (docs/1068 §6). `policies` counts listings whose seller asks for an NDA; `signatures`
    counts NDAs signed. Turning it on sends nothing to anybody: a seller opts a listing in, a buyer
    chooses to sign. marketplace.view or marketplace.manage.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetMarketplaceDealRoomSwitchResponse200
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | GetMarketplaceDealRoomSwitchResponse200]:
    """The deal-room switch (NDA per listing, identity hidden until signed) — staff.

     s1014 L69 (docs/1068 §6). `policies` counts listings whose seller asks for an NDA; `signatures`
    counts NDAs signed. Turning it on sends nothing to anybody: a seller opts a listing in, a buyer
    chooses to sign. marketplace.view or marketplace.manage.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetMarketplaceDealRoomSwitchResponse200]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | GetMarketplaceDealRoomSwitchResponse200 | None:
    """The deal-room switch (NDA per listing, identity hidden until signed) — staff.

     s1014 L69 (docs/1068 §6). `policies` counts listings whose seller asks for an NDA; `signatures`
    counts NDAs signed. Turning it on sends nothing to anybody: a seller opts a listing in, a buyer
    chooses to sign. marketplace.view or marketplace.manage.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetMarketplaceDealRoomSwitchResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
