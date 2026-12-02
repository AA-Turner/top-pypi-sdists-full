from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_copy_winners_envelope import AdsCopyWinnersEnvelope
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ads/connections/{connection_id}/copy-winners".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdsCopyWinnersEnvelope | Error | None:
    if response.status_code == 200:
        response_200 = AdsCopyWinnersEnvelope.from_dict(response.json())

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
) -> Response[AdsCopyWinnersEnvelope | Error]:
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
) -> Response[AdsCopyWinnersEnvelope | Error]:
    """Copy winners across your own accounts and countries - settings and the last run (za-N5).

     Gated on `ads.view`. On the caller's own connection. The daily audit (Temporal) finds the responsive
    search ads that win in a campaign on FIRST-PARTY conversions only (a one-sided two-proportion test
    against the campaign's other ads at `confidence_pct`, with at least `min_clicks` clicks and
    `min_conversions` conversions over `lookback_days`) and offers each winner - its ad and keyword set
    - to the same org's other campaigns, countries and connected accounts on the same website,
    translated in one batched call where the language differs and checked by the ad-quality gate
    (docs/1006 §91). Copies are ordinary changes on the TARGET connection (`listAdsChanges`): approve-
    first in mode `suggest`; approved at once with Undo in mode `auto` when that account's `campaigns`
    class is Automatic. `pending` counts this account's copies waiting anywhere in the org. Read from
    stored rows, never a network call in the request.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsCopyWinnersEnvelope | Error]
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
) -> AdsCopyWinnersEnvelope | Error | None:
    """Copy winners across your own accounts and countries - settings and the last run (za-N5).

     Gated on `ads.view`. On the caller's own connection. The daily audit (Temporal) finds the responsive
    search ads that win in a campaign on FIRST-PARTY conversions only (a one-sided two-proportion test
    against the campaign's other ads at `confidence_pct`, with at least `min_clicks` clicks and
    `min_conversions` conversions over `lookback_days`) and offers each winner - its ad and keyword set
    - to the same org's other campaigns, countries and connected accounts on the same website,
    translated in one batched call where the language differs and checked by the ad-quality gate
    (docs/1006 §91). Copies are ordinary changes on the TARGET connection (`listAdsChanges`): approve-
    first in mode `suggest`; approved at once with Undo in mode `auto` when that account's `campaigns`
    class is Automatic. `pending` counts this account's copies waiting anywhere in the org. Read from
    stored rows, never a network call in the request.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsCopyWinnersEnvelope | Error
    """

    return sync_detailed(
        connection_id=connection_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdsCopyWinnersEnvelope | Error]:
    """Copy winners across your own accounts and countries - settings and the last run (za-N5).

     Gated on `ads.view`. On the caller's own connection. The daily audit (Temporal) finds the responsive
    search ads that win in a campaign on FIRST-PARTY conversions only (a one-sided two-proportion test
    against the campaign's other ads at `confidence_pct`, with at least `min_clicks` clicks and
    `min_conversions` conversions over `lookback_days`) and offers each winner - its ad and keyword set
    - to the same org's other campaigns, countries and connected accounts on the same website,
    translated in one batched call where the language differs and checked by the ad-quality gate
    (docs/1006 §91). Copies are ordinary changes on the TARGET connection (`listAdsChanges`): approve-
    first in mode `suggest`; approved at once with Undo in mode `auto` when that account's `campaigns`
    class is Automatic. `pending` counts this account's copies waiting anywhere in the org. Read from
    stored rows, never a network call in the request.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsCopyWinnersEnvelope | Error]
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
) -> AdsCopyWinnersEnvelope | Error | None:
    """Copy winners across your own accounts and countries - settings and the last run (za-N5).

     Gated on `ads.view`. On the caller's own connection. The daily audit (Temporal) finds the responsive
    search ads that win in a campaign on FIRST-PARTY conversions only (a one-sided two-proportion test
    against the campaign's other ads at `confidence_pct`, with at least `min_clicks` clicks and
    `min_conversions` conversions over `lookback_days`) and offers each winner - its ad and keyword set
    - to the same org's other campaigns, countries and connected accounts on the same website,
    translated in one batched call where the language differs and checked by the ad-quality gate
    (docs/1006 §91). Copies are ordinary changes on the TARGET connection (`listAdsChanges`): approve-
    first in mode `suggest`; approved at once with Undo in mode `auto` when that account's `campaigns`
    class is Automatic. `pending` counts this account's copies waiting anywhere in the org. Read from
    stored rows, never a network call in the request.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsCopyWinnersEnvelope | Error
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
        )
    ).parsed
