from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.zinn_campaigns_channels import ZinnCampaignsChannels
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/zinn-campaigns/channels",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ZinnCampaignsChannels | None:
    if response.status_code == 200:
        response_200 = ZinnCampaignsChannels.from_dict(response.json())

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
) -> Response[Error | ZinnCampaignsChannels]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ZinnCampaignsChannels]:
    """Zinn® Campaigns SMS/WhatsApp settings and every open per-customer pause (staff).

     The channel settings row (switches, pilot organisations, provider ids, margin and the spike-guard
    parameters) and every pause still open, newest first, with the organisation's name. A pause is per
    customer: the spike guard opens one when an organisation sends far above its own hourly baseline,
    and staff resume it here after checking with the customer. Requires `abuse.view` or
    `billing.entitlement.manage`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ZinnCampaignsChannels]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | ZinnCampaignsChannels | None:
    """Zinn® Campaigns SMS/WhatsApp settings and every open per-customer pause (staff).

     The channel settings row (switches, pilot organisations, provider ids, margin and the spike-guard
    parameters) and every pause still open, newest first, with the organisation's name. A pause is per
    customer: the spike guard opens one when an organisation sends far above its own hourly baseline,
    and staff resume it here after checking with the customer. Requires `abuse.view` or
    `billing.entitlement.manage`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ZinnCampaignsChannels
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ZinnCampaignsChannels]:
    """Zinn® Campaigns SMS/WhatsApp settings and every open per-customer pause (staff).

     The channel settings row (switches, pilot organisations, provider ids, margin and the spike-guard
    parameters) and every pause still open, newest first, with the organisation's name. A pause is per
    customer: the spike guard opens one when an organisation sends far above its own hourly baseline,
    and staff resume it here after checking with the customer. Requires `abuse.view` or
    `billing.entitlement.manage`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ZinnCampaignsChannels]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | ZinnCampaignsChannels | None:
    """Zinn® Campaigns SMS/WhatsApp settings and every open per-customer pause (staff).

     The channel settings row (switches, pilot organisations, provider ids, margin and the spike-guard
    parameters) and every pause still open, newest first, with the organisation's name. A pause is per
    customer: the spike guard opens one when an organisation sends far above its own hourly baseline,
    and staff resume it here after checking with the customer. Requires `abuse.view` or
    `billing.entitlement.manage`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ZinnCampaignsChannels
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
