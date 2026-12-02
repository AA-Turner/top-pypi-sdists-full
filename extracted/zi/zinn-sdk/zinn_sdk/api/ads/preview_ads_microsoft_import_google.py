from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.preview_ads_microsoft_import_google_response_200 import PreviewAdsMicrosoftImportGoogleResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    connection_id: UUID,
    *,
    google_connection_id: UUID,
    max_cpc_micros: int | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_google_connection_id = str(google_connection_id)
    params["google_connection_id"] = json_google_connection_id

    params["max_cpc_micros"] = max_cpc_micros

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ads/connections/{connection_id}/microsoft/import-google".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PreviewAdsMicrosoftImportGoogleResponse200 | None:
    if response.status_code == 200:
        response_200 = PreviewAdsMicrosoftImportGoogleResponse200.from_dict(response.json())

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
) -> Response[Error | PreviewAdsMicrosoftImportGoogleResponse200]:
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
    google_connection_id: UUID,
    max_cpc_micros: int | Unset = UNSET,
) -> Response[Error | PreviewAdsMicrosoftImportGoogleResponse200]:
    """What importing the org's Google Ads Search campaigns into this Microsoft account would queue
    (za-39).

     Gated on `ads.view`. `connection_id` is a Microsoft Advertising connection, `google_connection_id` a
    Google Ads connection of the same org (else `422` `refusal.adsconnect.importNotOnNetwork`; different
    currencies `importCurrency`; an account whose currency is unknown `importCurrencyUnknown`; a failed
    read `importReadFailed`, whose `error.failure` is the classified `VendorFailure` of the network that
    failed: an outage, the customer's own credential, or ours, §2.57). Reads both networks, writes
    nothing. Each enabled Google campaign is listed: a Search campaign is `ready` or says why it cannot
    be copied, any other type (Performance Max, Display, Shopping, Video) is `notSearch`; a name already
    live in Microsoft or already imported is `alreadyThere`; a campaign with no daily budget (a Google
    total budget) is `noDailyBudget`, never `ready` (docs/1006 §103).

    Args:
        connection_id (UUID):
        google_connection_id (UUID):
        max_cpc_micros (int | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PreviewAdsMicrosoftImportGoogleResponse200]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        google_connection_id=google_connection_id,
        max_cpc_micros=max_cpc_micros,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    google_connection_id: UUID,
    max_cpc_micros: int | Unset = UNSET,
) -> Error | PreviewAdsMicrosoftImportGoogleResponse200 | None:
    """What importing the org's Google Ads Search campaigns into this Microsoft account would queue
    (za-39).

     Gated on `ads.view`. `connection_id` is a Microsoft Advertising connection, `google_connection_id` a
    Google Ads connection of the same org (else `422` `refusal.adsconnect.importNotOnNetwork`; different
    currencies `importCurrency`; an account whose currency is unknown `importCurrencyUnknown`; a failed
    read `importReadFailed`, whose `error.failure` is the classified `VendorFailure` of the network that
    failed: an outage, the customer's own credential, or ours, §2.57). Reads both networks, writes
    nothing. Each enabled Google campaign is listed: a Search campaign is `ready` or says why it cannot
    be copied, any other type (Performance Max, Display, Shopping, Video) is `notSearch`; a name already
    live in Microsoft or already imported is `alreadyThere`; a campaign with no daily budget (a Google
    total budget) is `noDailyBudget`, never `ready` (docs/1006 §103).

    Args:
        connection_id (UUID):
        google_connection_id (UUID):
        max_cpc_micros (int | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PreviewAdsMicrosoftImportGoogleResponse200
    """

    return sync_detailed(
        connection_id=connection_id,
        client=client,
        google_connection_id=google_connection_id,
        max_cpc_micros=max_cpc_micros,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    google_connection_id: UUID,
    max_cpc_micros: int | Unset = UNSET,
) -> Response[Error | PreviewAdsMicrosoftImportGoogleResponse200]:
    """What importing the org's Google Ads Search campaigns into this Microsoft account would queue
    (za-39).

     Gated on `ads.view`. `connection_id` is a Microsoft Advertising connection, `google_connection_id` a
    Google Ads connection of the same org (else `422` `refusal.adsconnect.importNotOnNetwork`; different
    currencies `importCurrency`; an account whose currency is unknown `importCurrencyUnknown`; a failed
    read `importReadFailed`, whose `error.failure` is the classified `VendorFailure` of the network that
    failed: an outage, the customer's own credential, or ours, §2.57). Reads both networks, writes
    nothing. Each enabled Google campaign is listed: a Search campaign is `ready` or says why it cannot
    be copied, any other type (Performance Max, Display, Shopping, Video) is `notSearch`; a name already
    live in Microsoft or already imported is `alreadyThere`; a campaign with no daily budget (a Google
    total budget) is `noDailyBudget`, never `ready` (docs/1006 §103).

    Args:
        connection_id (UUID):
        google_connection_id (UUID):
        max_cpc_micros (int | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PreviewAdsMicrosoftImportGoogleResponse200]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        google_connection_id=google_connection_id,
        max_cpc_micros=max_cpc_micros,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    google_connection_id: UUID,
    max_cpc_micros: int | Unset = UNSET,
) -> Error | PreviewAdsMicrosoftImportGoogleResponse200 | None:
    """What importing the org's Google Ads Search campaigns into this Microsoft account would queue
    (za-39).

     Gated on `ads.view`. `connection_id` is a Microsoft Advertising connection, `google_connection_id` a
    Google Ads connection of the same org (else `422` `refusal.adsconnect.importNotOnNetwork`; different
    currencies `importCurrency`; an account whose currency is unknown `importCurrencyUnknown`; a failed
    read `importReadFailed`, whose `error.failure` is the classified `VendorFailure` of the network that
    failed: an outage, the customer's own credential, or ours, §2.57). Reads both networks, writes
    nothing. Each enabled Google campaign is listed: a Search campaign is `ready` or says why it cannot
    be copied, any other type (Performance Max, Display, Shopping, Video) is `notSearch`; a name already
    live in Microsoft or already imported is `alreadyThere`; a campaign with no daily budget (a Google
    total budget) is `noDailyBudget`, never `ready` (docs/1006 §103).

    Args:
        connection_id (UUID):
        google_connection_id (UUID):
        max_cpc_micros (int | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PreviewAdsMicrosoftImportGoogleResponse200
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
            google_connection_id=google_connection_id,
            max_cpc_micros=max_cpc_micros,
        )
    ).parsed
