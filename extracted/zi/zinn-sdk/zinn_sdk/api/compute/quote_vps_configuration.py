from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.quote_vps_configuration_interval import QuoteVpsConfigurationInterval
from ...models.quote_vps_configuration_response_200 import QuoteVpsConfigurationResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    size: str,
    interval: QuoteVpsConfigurationInterval | Unset = QuoteVpsConfigurationInterval.MONTHLY,
    image: str | Unset = UNSET,
    cpanel: str | Unset = UNSET,
    backup: bool | Unset = UNSET,
    disk_gb: int | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["size"] = size

    json_interval: str | Unset = UNSET
    if not isinstance(interval, Unset):
        json_interval = interval.value

    params["interval"] = json_interval

    params["image"] = image

    params["cpanel"] = cpanel

    params["backup"] = backup

    params["disk_gb"] = disk_gb

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/compute/vps/quote",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | QuoteVpsConfigurationResponse200 | None:
    if response.status_code == 200:
        response_200 = QuoteVpsConfigurationResponse200.from_dict(response.json())

        return response_200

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
) -> Response[Error | QuoteVpsConfigurationResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    size: str,
    interval: QuoteVpsConfigurationInterval | Unset = QuoteVpsConfigurationInterval.MONTHLY,
    image: str | Unset = UNSET,
    cpanel: str | Unset = UNSET,
    backup: bool | Unset = UNSET,
    disk_gb: int | Unset = UNSET,
) -> Response[Error | QuoteVpsConfigurationResponse200]:
    """What one configured VPS costs, itemised.

     A **pure read** - it opens no transport, writes nothing and charges nothing. The order screen calls
    it on every change so the customer sees the real total before committing, rather than a machine
    price that grows at checkout once the options are applied.

    ⛔ The machine's own figure comes from its **plan**, never from the add-on catalogue. Two sources for
    one price is how a configurator and a checkout come to disagree. Requires `sites.view`.

    Args:
        size (str):
        interval (QuoteVpsConfigurationInterval | Unset):  Default:
            QuoteVpsConfigurationInterval.MONTHLY.
        image (str | Unset):
        cpanel (str | Unset):
        backup (bool | Unset):
        disk_gb (int | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | QuoteVpsConfigurationResponse200]
    """

    kwargs = _get_kwargs(
        size=size,
        interval=interval,
        image=image,
        cpanel=cpanel,
        backup=backup,
        disk_gb=disk_gb,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    size: str,
    interval: QuoteVpsConfigurationInterval | Unset = QuoteVpsConfigurationInterval.MONTHLY,
    image: str | Unset = UNSET,
    cpanel: str | Unset = UNSET,
    backup: bool | Unset = UNSET,
    disk_gb: int | Unset = UNSET,
) -> Error | QuoteVpsConfigurationResponse200 | None:
    """What one configured VPS costs, itemised.

     A **pure read** - it opens no transport, writes nothing and charges nothing. The order screen calls
    it on every change so the customer sees the real total before committing, rather than a machine
    price that grows at checkout once the options are applied.

    ⛔ The machine's own figure comes from its **plan**, never from the add-on catalogue. Two sources for
    one price is how a configurator and a checkout come to disagree. Requires `sites.view`.

    Args:
        size (str):
        interval (QuoteVpsConfigurationInterval | Unset):  Default:
            QuoteVpsConfigurationInterval.MONTHLY.
        image (str | Unset):
        cpanel (str | Unset):
        backup (bool | Unset):
        disk_gb (int | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | QuoteVpsConfigurationResponse200
    """

    return sync_detailed(
        client=client,
        size=size,
        interval=interval,
        image=image,
        cpanel=cpanel,
        backup=backup,
        disk_gb=disk_gb,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    size: str,
    interval: QuoteVpsConfigurationInterval | Unset = QuoteVpsConfigurationInterval.MONTHLY,
    image: str | Unset = UNSET,
    cpanel: str | Unset = UNSET,
    backup: bool | Unset = UNSET,
    disk_gb: int | Unset = UNSET,
) -> Response[Error | QuoteVpsConfigurationResponse200]:
    """What one configured VPS costs, itemised.

     A **pure read** - it opens no transport, writes nothing and charges nothing. The order screen calls
    it on every change so the customer sees the real total before committing, rather than a machine
    price that grows at checkout once the options are applied.

    ⛔ The machine's own figure comes from its **plan**, never from the add-on catalogue. Two sources for
    one price is how a configurator and a checkout come to disagree. Requires `sites.view`.

    Args:
        size (str):
        interval (QuoteVpsConfigurationInterval | Unset):  Default:
            QuoteVpsConfigurationInterval.MONTHLY.
        image (str | Unset):
        cpanel (str | Unset):
        backup (bool | Unset):
        disk_gb (int | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | QuoteVpsConfigurationResponse200]
    """

    kwargs = _get_kwargs(
        size=size,
        interval=interval,
        image=image,
        cpanel=cpanel,
        backup=backup,
        disk_gb=disk_gb,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    size: str,
    interval: QuoteVpsConfigurationInterval | Unset = QuoteVpsConfigurationInterval.MONTHLY,
    image: str | Unset = UNSET,
    cpanel: str | Unset = UNSET,
    backup: bool | Unset = UNSET,
    disk_gb: int | Unset = UNSET,
) -> Error | QuoteVpsConfigurationResponse200 | None:
    """What one configured VPS costs, itemised.

     A **pure read** - it opens no transport, writes nothing and charges nothing. The order screen calls
    it on every change so the customer sees the real total before committing, rather than a machine
    price that grows at checkout once the options are applied.

    ⛔ The machine's own figure comes from its **plan**, never from the add-on catalogue. Two sources for
    one price is how a configurator and a checkout come to disagree. Requires `sites.view`.

    Args:
        size (str):
        interval (QuoteVpsConfigurationInterval | Unset):  Default:
            QuoteVpsConfigurationInterval.MONTHLY.
        image (str | Unset):
        cpanel (str | Unset):
        backup (bool | Unset):
        disk_gb (int | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | QuoteVpsConfigurationResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            size=size,
            interval=interval,
            image=image,
            cpanel=cpanel,
            backup=backup,
            disk_gb=disk_gb,
        )
    ).parsed
