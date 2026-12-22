from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.launch_network_card import LaunchNetworkCard
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    locale: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["locale"] = locale

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/launch-network",
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> LaunchNetworkCard | None:
    if response.status_code == 200:
        response_200 = LaunchNetworkCard.from_dict(response.json())

        return response_200

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[LaunchNetworkCard]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
) -> Response[LaunchNetworkCard]:
    """The launch-network card — the newest launches and one network site to launch on.

     slice 8 (owner). The owner's launch network, promoted in one small card in the dashboard and in V1.
    `newest` is at most three launches from thelaunchdirectory.com, newest first, read server-side and
    held for 900 seconds for every caller, so no customer's browser ever calls the network itself.
    `launch_on` is ONE network site, rotated by UTC day: the flagships alternate on even days and the
    rest of the network takes turns on odd days. When the directory cannot be read, `newest` is empty
    and `launch_on` is still present, so the card is never an error. Anonymous, no tenant data. Each
    `tagline` is served in `locale` once its translation is finished (the directory writes English, REG:
    f), and in English until then.

    Args:
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[LaunchNetworkCard]
    """

    kwargs = _get_kwargs(
        locale=locale,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
) -> LaunchNetworkCard | None:
    """The launch-network card — the newest launches and one network site to launch on.

     slice 8 (owner). The owner's launch network, promoted in one small card in the dashboard and in V1.
    `newest` is at most three launches from thelaunchdirectory.com, newest first, read server-side and
    held for 900 seconds for every caller, so no customer's browser ever calls the network itself.
    `launch_on` is ONE network site, rotated by UTC day: the flagships alternate on even days and the
    rest of the network takes turns on odd days. When the directory cannot be read, `newest` is empty
    and `launch_on` is still present, so the card is never an error. Anonymous, no tenant data. Each
    `tagline` is served in `locale` once its translation is finished (the directory writes English, REG:
    f), and in English until then.

    Args:
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        LaunchNetworkCard
    """

    return sync_detailed(
        client=client,
        locale=locale,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
) -> Response[LaunchNetworkCard]:
    """The launch-network card — the newest launches and one network site to launch on.

     slice 8 (owner). The owner's launch network, promoted in one small card in the dashboard and in V1.
    `newest` is at most three launches from thelaunchdirectory.com, newest first, read server-side and
    held for 900 seconds for every caller, so no customer's browser ever calls the network itself.
    `launch_on` is ONE network site, rotated by UTC day: the flagships alternate on even days and the
    rest of the network takes turns on odd days. When the directory cannot be read, `newest` is empty
    and `launch_on` is still present, so the card is never an error. Anonymous, no tenant data. Each
    `tagline` is served in `locale` once its translation is finished (the directory writes English, REG:
    f), and in English until then.

    Args:
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[LaunchNetworkCard]
    """

    kwargs = _get_kwargs(
        locale=locale,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
) -> LaunchNetworkCard | None:
    """The launch-network card — the newest launches and one network site to launch on.

     slice 8 (owner). The owner's launch network, promoted in one small card in the dashboard and in V1.
    `newest` is at most three launches from thelaunchdirectory.com, newest first, read server-side and
    held for 900 seconds for every caller, so no customer's browser ever calls the network itself.
    `launch_on` is ONE network site, rotated by UTC day: the flagships alternate on even days and the
    rest of the network takes turns on odd days. When the directory cannot be read, `newest` is empty
    and `launch_on` is still present, so the card is never an error. Anonymous, no tenant data. Each
    `tagline` is served in `locale` once its translation is finished (the directory writes English, REG:
    f), and in English until then.

    Args:
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        LaunchNetworkCard
    """

    return (
        await asyncio_detailed(
            client=client,
            locale=locale,
        )
    ).parsed
