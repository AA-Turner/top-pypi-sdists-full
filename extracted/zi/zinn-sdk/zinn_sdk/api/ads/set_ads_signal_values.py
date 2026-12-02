from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_signal_values import AdsSignalValues
from ...models.ads_signal_values_settings import AdsSignalValuesSettings
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
    *,
    body: AdsSignalValuesSettings,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/ads/connections/{connection_id}/signal-values".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdsSignalValues | Error | None:
    if response.status_code == 200:
        response_200 = AdsSignalValues.from_dict(response.json())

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
) -> Response[AdsSignalValues | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdsSignalValuesSettings,
) -> Response[AdsSignalValues | Error]:
    """Send or only measure a signal's value, set your own value, or choose its action.

     Gated on `ads.manage`; audit action `ads.signal_values`. Per named signal: `auto` (true = the daily
    step sets the measured value on the conversion action whenever it moves, through the account's
    approval setting for conversion changes; false = measure only), `override_minor` (the customer's own
    value, minor units of the account currency; `null` = the measured one) and `action` (a Google Ads
    conversion action resource name; `""` = the account's upload action for that kind). Fields not sent
    are left as they are. A signal named twice, or an action that is not a conversion action, is a 422
    and nothing is saved. Nothing is sent to the network here.

    Args:
        connection_id (UUID):
        body (AdsSignalValuesSettings):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsSignalValues | Error]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdsSignalValuesSettings,
) -> AdsSignalValues | Error | None:
    """Send or only measure a signal's value, set your own value, or choose its action.

     Gated on `ads.manage`; audit action `ads.signal_values`. Per named signal: `auto` (true = the daily
    step sets the measured value on the conversion action whenever it moves, through the account's
    approval setting for conversion changes; false = measure only), `override_minor` (the customer's own
    value, minor units of the account currency; `null` = the measured one) and `action` (a Google Ads
    conversion action resource name; `""` = the account's upload action for that kind). Fields not sent
    are left as they are. A signal named twice, or an action that is not a conversion action, is a 422
    and nothing is saved. Nothing is sent to the network here.

    Args:
        connection_id (UUID):
        body (AdsSignalValuesSettings):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsSignalValues | Error
    """

    return sync_detailed(
        connection_id=connection_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdsSignalValuesSettings,
) -> Response[AdsSignalValues | Error]:
    """Send or only measure a signal's value, set your own value, or choose its action.

     Gated on `ads.manage`; audit action `ads.signal_values`. Per named signal: `auto` (true = the daily
    step sets the measured value on the conversion action whenever it moves, through the account's
    approval setting for conversion changes; false = measure only), `override_minor` (the customer's own
    value, minor units of the account currency; `null` = the measured one) and `action` (a Google Ads
    conversion action resource name; `""` = the account's upload action for that kind). Fields not sent
    are left as they are. A signal named twice, or an action that is not a conversion action, is a 422
    and nothing is saved. Nothing is sent to the network here.

    Args:
        connection_id (UUID):
        body (AdsSignalValuesSettings):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsSignalValues | Error]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdsSignalValuesSettings,
) -> AdsSignalValues | Error | None:
    """Send or only measure a signal's value, set your own value, or choose its action.

     Gated on `ads.manage`; audit action `ads.signal_values`. Per named signal: `auto` (true = the daily
    step sets the measured value on the conversion action whenever it moves, through the account's
    approval setting for conversion changes; false = measure only), `override_minor` (the customer's own
    value, minor units of the account currency; `null` = the measured one) and `action` (a Google Ads
    conversion action resource name; `""` = the account's upload action for that kind). Fields not sent
    are left as they are. A signal named twice, or an action that is not a conversion action, is a 422
    and nothing is saved. Nothing is sent to the network here.

    Args:
        connection_id (UUID):
        body (AdsSignalValuesSettings):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsSignalValues | Error
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
            body=body,
        )
    ).parsed
