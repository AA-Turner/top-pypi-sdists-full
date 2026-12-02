from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.get_ads_imported_account_response_200 import GetAdsImportedAccountResponse200
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ads/connections/{connection_id}/imported".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | GetAdsImportedAccountResponse200 | None:
    if response.status_code == 200:
        response_200 = GetAdsImportedAccountResponse200.from_dict(response.json())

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
) -> Response[Error | GetAdsImportedAccountResponse200]:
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
) -> Response[Error | GetAdsImportedAccountResponse200]:
    """The connected Google Ads account's whole structure as last read (za-262).

     Gated on `ads.view`. Read on Temporal when the account is connected, on Refresh and weekly by the
    daily audit — never Google in the request. `state` is `notRead` until the first read, `ok` with
    `import`, or `failed` with `error` (a failed read never shows old figures as current). `import`
    carries the account's campaigns (status, channel, daily budget in micros, shared budget, bid
    strategy and its target, Google's bidding-strategy status, ad groups, keywords by match type, ads,
    negatives, location targets), its conversion actions and totals. Read only: nothing is written to
    the account. A connection on another network is a `422` `refusal.adsconnect.platformNotSupported`.
    `history` (za-263) is the account's OWN history read back month by month to the retention edge (400
    days) after the first read — `null` until it starts; its figures are the ad-group totals now stored.
    `plan` (za-265) is the optimisation plan built from that history once it is read (and at most weekly
    after) — `null` until then: what WORKS (kept and protected from automatic pauses), the measured
    waste and the structural steps, every write a PENDING change in the approvals queue (`change_id`),
    never applied by itself.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetAdsImportedAccountResponse200]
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
) -> Error | GetAdsImportedAccountResponse200 | None:
    """The connected Google Ads account's whole structure as last read (za-262).

     Gated on `ads.view`. Read on Temporal when the account is connected, on Refresh and weekly by the
    daily audit — never Google in the request. `state` is `notRead` until the first read, `ok` with
    `import`, or `failed` with `error` (a failed read never shows old figures as current). `import`
    carries the account's campaigns (status, channel, daily budget in micros, shared budget, bid
    strategy and its target, Google's bidding-strategy status, ad groups, keywords by match type, ads,
    negatives, location targets), its conversion actions and totals. Read only: nothing is written to
    the account. A connection on another network is a `422` `refusal.adsconnect.platformNotSupported`.
    `history` (za-263) is the account's OWN history read back month by month to the retention edge (400
    days) after the first read — `null` until it starts; its figures are the ad-group totals now stored.
    `plan` (za-265) is the optimisation plan built from that history once it is read (and at most weekly
    after) — `null` until then: what WORKS (kept and protected from automatic pauses), the measured
    waste and the structural steps, every write a PENDING change in the approvals queue (`change_id`),
    never applied by itself.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetAdsImportedAccountResponse200
    """

    return sync_detailed(
        connection_id=connection_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | GetAdsImportedAccountResponse200]:
    """The connected Google Ads account's whole structure as last read (za-262).

     Gated on `ads.view`. Read on Temporal when the account is connected, on Refresh and weekly by the
    daily audit — never Google in the request. `state` is `notRead` until the first read, `ok` with
    `import`, or `failed` with `error` (a failed read never shows old figures as current). `import`
    carries the account's campaigns (status, channel, daily budget in micros, shared budget, bid
    strategy and its target, Google's bidding-strategy status, ad groups, keywords by match type, ads,
    negatives, location targets), its conversion actions and totals. Read only: nothing is written to
    the account. A connection on another network is a `422` `refusal.adsconnect.platformNotSupported`.
    `history` (za-263) is the account's OWN history read back month by month to the retention edge (400
    days) after the first read — `null` until it starts; its figures are the ad-group totals now stored.
    `plan` (za-265) is the optimisation plan built from that history once it is read (and at most weekly
    after) — `null` until then: what WORKS (kept and protected from automatic pauses), the measured
    waste and the structural steps, every write a PENDING change in the approvals queue (`change_id`),
    never applied by itself.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetAdsImportedAccountResponse200]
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
) -> Error | GetAdsImportedAccountResponse200 | None:
    """The connected Google Ads account's whole structure as last read (za-262).

     Gated on `ads.view`. Read on Temporal when the account is connected, on Refresh and weekly by the
    daily audit — never Google in the request. `state` is `notRead` until the first read, `ok` with
    `import`, or `failed` with `error` (a failed read never shows old figures as current). `import`
    carries the account's campaigns (status, channel, daily budget in micros, shared budget, bid
    strategy and its target, Google's bidding-strategy status, ad groups, keywords by match type, ads,
    negatives, location targets), its conversion actions and totals. Read only: nothing is written to
    the account. A connection on another network is a `422` `refusal.adsconnect.platformNotSupported`.
    `history` (za-263) is the account's OWN history read back month by month to the retention edge (400
    days) after the first read — `null` until it starts; its figures are the ad-group totals now stored.
    `plan` (za-265) is the optimisation plan built from that history once it is read (and at most weekly
    after) — `null` until then: what WORKS (kept and protected from automatic pauses), the measured
    waste and the structural steps, every write a PENDING change in the approvals queue (`change_id`),
    never applied by itself.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetAdsImportedAccountResponse200
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
        )
    ).parsed
