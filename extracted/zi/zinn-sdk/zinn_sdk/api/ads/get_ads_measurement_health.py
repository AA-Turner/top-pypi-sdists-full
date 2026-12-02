from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_measurement_health import AdsMeasurementHealth
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ads/connections/{connection_id}/measurement-health".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdsMeasurementHealth | Error | None:
    if response.status_code == 200:
        response_200 = AdsMeasurementHealth.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AdsMeasurementHealth | Error]:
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
) -> Response[AdsMeasurementHealth | Error]:
    """Optimisation score, conversion goals, offline uploads and PMax automation (za-253).

     Gated on `ads.view`. What the daily audit's measurement-health step stored for the caller's own
    connection (docs/1006 §ADSOPT), never a network call in the request: Google's optimisation score in
    basis points (`score_bp`, 9307 = 93.07%) with one point per day (`trend`, last 30 days), each
    enabled campaign's score, the conversion goals that count nothing because their category has no
    enabled primary action (`goals.missing`: a campaign with nothing left to bid for, a person must
    choose one; `goals.suggested`: one click to take a goal out of bidding; `goals.switched_off`: done
    by the autopilot, with Undo on the findings list), the offline-conversion uploads Google reports
    failing in the last two days (`uploads`, with Google's error code), and each Performance Max
    campaign's asset-automation switches (`automation`, read only). `checked_at` is null before the
    first audit.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsMeasurementHealth | Error]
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
) -> AdsMeasurementHealth | Error | None:
    """Optimisation score, conversion goals, offline uploads and PMax automation (za-253).

     Gated on `ads.view`. What the daily audit's measurement-health step stored for the caller's own
    connection (docs/1006 §ADSOPT), never a network call in the request: Google's optimisation score in
    basis points (`score_bp`, 9307 = 93.07%) with one point per day (`trend`, last 30 days), each
    enabled campaign's score, the conversion goals that count nothing because their category has no
    enabled primary action (`goals.missing`: a campaign with nothing left to bid for, a person must
    choose one; `goals.suggested`: one click to take a goal out of bidding; `goals.switched_off`: done
    by the autopilot, with Undo on the findings list), the offline-conversion uploads Google reports
    failing in the last two days (`uploads`, with Google's error code), and each Performance Max
    campaign's asset-automation switches (`automation`, read only). `checked_at` is null before the
    first audit.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsMeasurementHealth | Error
    """

    return sync_detailed(
        connection_id=connection_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdsMeasurementHealth | Error]:
    """Optimisation score, conversion goals, offline uploads and PMax automation (za-253).

     Gated on `ads.view`. What the daily audit's measurement-health step stored for the caller's own
    connection (docs/1006 §ADSOPT), never a network call in the request: Google's optimisation score in
    basis points (`score_bp`, 9307 = 93.07%) with one point per day (`trend`, last 30 days), each
    enabled campaign's score, the conversion goals that count nothing because their category has no
    enabled primary action (`goals.missing`: a campaign with nothing left to bid for, a person must
    choose one; `goals.suggested`: one click to take a goal out of bidding; `goals.switched_off`: done
    by the autopilot, with Undo on the findings list), the offline-conversion uploads Google reports
    failing in the last two days (`uploads`, with Google's error code), and each Performance Max
    campaign's asset-automation switches (`automation`, read only). `checked_at` is null before the
    first audit.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsMeasurementHealth | Error]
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
) -> AdsMeasurementHealth | Error | None:
    """Optimisation score, conversion goals, offline uploads and PMax automation (za-253).

     Gated on `ads.view`. What the daily audit's measurement-health step stored for the caller's own
    connection (docs/1006 §ADSOPT), never a network call in the request: Google's optimisation score in
    basis points (`score_bp`, 9307 = 93.07%) with one point per day (`trend`, last 30 days), each
    enabled campaign's score, the conversion goals that count nothing because their category has no
    enabled primary action (`goals.missing`: a campaign with nothing left to bid for, a person must
    choose one; `goals.suggested`: one click to take a goal out of bidding; `goals.switched_off`: done
    by the autopilot, with Undo on the findings list), the offline-conversion uploads Google reports
    failing in the last two days (`uploads`, with Google's error code), and each Performance Max
    campaign's asset-automation switches (`automation`, read only). `checked_at` is null before the
    first audit.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsMeasurementHealth | Error
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
        )
    ).parsed
