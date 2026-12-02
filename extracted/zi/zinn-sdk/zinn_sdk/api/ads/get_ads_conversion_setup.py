from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_conversion_setup import AdsConversionSetup
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ads/connections/{connection_id}/conversion-setup".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdsConversionSetup | Error | None:
    if response.status_code == 200:
        response_200 = AdsConversionSetup.from_dict(response.json())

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
) -> Response[AdsConversionSetup | Error]:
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
) -> Response[AdsConversionSetup | Error]:
    """Conversion setup — GA4 key-event import or the server-side upload, each measured (za-12).

     Gated on `ads.view`. Reads the account live (every conversion action, the upload actions and, for
    the chosen GA4 key events, the conversions credited over the last `quiet_days`) and spends nothing.
    `ga4` (Google only; `{}` on Microsoft) lists the key events of every GA4 property linked to the ad
    account — Google shows one not yet imported as `HIDDEN`. `server` says whether the upload action
    exists, which outcome kinds use it and how many real outcomes arrived and were uploaded in the
    window. Each step carries a measured `state`. `quiet_days` is the customer's own window;
    `recommended_quiet_days` our default. A read that failed leaves the steps `unreadable` with
    `failure` (a `VendorFailure`).

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsConversionSetup | Error]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> AdsConversionSetup | Error | None:
    """Conversion setup — GA4 key-event import or the server-side upload, each measured (za-12).

     Gated on `ads.view`. Reads the account live (every conversion action, the upload actions and, for
    the chosen GA4 key events, the conversions credited over the last `quiet_days`) and spends nothing.
    `ga4` (Google only; `{}` on Microsoft) lists the key events of every GA4 property linked to the ad
    account — Google shows one not yet imported as `HIDDEN`. `server` says whether the upload action
    exists, which outcome kinds use it and how many real outcomes arrived and were uploaded in the
    window. Each step carries a measured `state`. `quiet_days` is the customer's own window;
    `recommended_quiet_days` our default. A read that failed leaves the steps `unreadable` with
    `failure` (a `VendorFailure`).

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsConversionSetup | Error
    """

    return sync_detailed(
        connection_id=connection_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdsConversionSetup | Error]:
    """Conversion setup — GA4 key-event import or the server-side upload, each measured (za-12).

     Gated on `ads.view`. Reads the account live (every conversion action, the upload actions and, for
    the chosen GA4 key events, the conversions credited over the last `quiet_days`) and spends nothing.
    `ga4` (Google only; `{}` on Microsoft) lists the key events of every GA4 property linked to the ad
    account — Google shows one not yet imported as `HIDDEN`. `server` says whether the upload action
    exists, which outcome kinds use it and how many real outcomes arrived and were uploaded in the
    window. Each step carries a measured `state`. `quiet_days` is the customer's own window;
    `recommended_quiet_days` our default. A read that failed leaves the steps `unreadable` with
    `failure` (a `VendorFailure`).

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsConversionSetup | Error]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> AdsConversionSetup | Error | None:
    """Conversion setup — GA4 key-event import or the server-side upload, each measured (za-12).

     Gated on `ads.view`. Reads the account live (every conversion action, the upload actions and, for
    the chosen GA4 key events, the conversions credited over the last `quiet_days`) and spends nothing.
    `ga4` (Google only; `{}` on Microsoft) lists the key events of every GA4 property linked to the ad
    account — Google shows one not yet imported as `HIDDEN`. `server` says whether the upload action
    exists, which outcome kinds use it and how many real outcomes arrived and were uploaded in the
    window. Each step carries a measured `state`. `quiet_days` is the customer's own window;
    `recommended_quiet_days` our default. A read that failed leaves the steps `unreadable` with
    `failure` (a `VendorFailure`).

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsConversionSetup | Error
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
        )
    ).parsed
