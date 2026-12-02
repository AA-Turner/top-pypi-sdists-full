from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.get_ads_next_country_response_200 import GetAdsNextCountryResponse200
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ads/connections/{connection_id}/next-country".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | GetAdsNextCountryResponse200 | None:
    if response.status_code == 200:
        response_200 = GetAdsNextCountryResponse200.from_dict(response.json())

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
) -> Response[Error | GetAdsNextCountryResponse200]:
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
) -> Response[Error | GetAdsNextCountryResponse200]:
    """The countries this account could open next, ranked, and the one approve-only proposal (za-N10).

     Gated on `ads.view`. The latest reading the connection's audit stored (docs/1006 §NEXTCOUNTRY;
    refreshed at most every `cadence_days` days) — never a network call in the request. Evidence is
    FIRST-PARTY only: for the platform's own account our billing (paid, non-refunded invoices NET in USD
    and sign-ups, by billing country, `basis` `billing`); for a customer's account their product's
    upgrades and sign-ups on this connection (`basis` `product`). A candidate is a country Google can
    target that brought evidence and that no campaign reaches yet. `searches` and `cpc_micros` come from
    Google's Keyword Planner for the core campaign's keywords (the searches-weighted mid-point of the
    top-of-page bid range, account currency micros). Country `verdict`: `open` (qualifies; the best is
    proposed), `notBuying` (buying countries only, no sale), `fewSignals`, `excluded`, `noSearchVolume`,
    `noCoreKeywords`. `risks`: `signupsOnly`, `thinEvidence`, `noSearchVolume`, `cpcAboveAccount`,
    `adsNotInLocalLanguage`, `noVatRateOnFile`. `tax` (platform account only): `regime` `uk` / `eu_oss`
    / `outside` and the `rate_bps` row in force. `outcome`: `queued`, `alreadyProposed`,
    `proposalWaiting`, `campaignsOff`, `refused:adBelowGood`, `refused:collision` (with the `collisions`
    dropped), `noAdGroups`, or empty. `state` `noFirstParty` when the window holds no first-party
    evidence at all (nothing is judged); `nothingNew` when every evidenced country is already reached.
    `reading` is `null` before the first audit. The proposal is ONE pending change in the connection's
    change queue (`pending_change_id`), approve-only: never approved by the autopilot, whatever the
    modes say.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetAdsNextCountryResponse200]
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
) -> Error | GetAdsNextCountryResponse200 | None:
    """The countries this account could open next, ranked, and the one approve-only proposal (za-N10).

     Gated on `ads.view`. The latest reading the connection's audit stored (docs/1006 §NEXTCOUNTRY;
    refreshed at most every `cadence_days` days) — never a network call in the request. Evidence is
    FIRST-PARTY only: for the platform's own account our billing (paid, non-refunded invoices NET in USD
    and sign-ups, by billing country, `basis` `billing`); for a customer's account their product's
    upgrades and sign-ups on this connection (`basis` `product`). A candidate is a country Google can
    target that brought evidence and that no campaign reaches yet. `searches` and `cpc_micros` come from
    Google's Keyword Planner for the core campaign's keywords (the searches-weighted mid-point of the
    top-of-page bid range, account currency micros). Country `verdict`: `open` (qualifies; the best is
    proposed), `notBuying` (buying countries only, no sale), `fewSignals`, `excluded`, `noSearchVolume`,
    `noCoreKeywords`. `risks`: `signupsOnly`, `thinEvidence`, `noSearchVolume`, `cpcAboveAccount`,
    `adsNotInLocalLanguage`, `noVatRateOnFile`. `tax` (platform account only): `regime` `uk` / `eu_oss`
    / `outside` and the `rate_bps` row in force. `outcome`: `queued`, `alreadyProposed`,
    `proposalWaiting`, `campaignsOff`, `refused:adBelowGood`, `refused:collision` (with the `collisions`
    dropped), `noAdGroups`, or empty. `state` `noFirstParty` when the window holds no first-party
    evidence at all (nothing is judged); `nothingNew` when every evidenced country is already reached.
    `reading` is `null` before the first audit. The proposal is ONE pending change in the connection's
    change queue (`pending_change_id`), approve-only: never approved by the autopilot, whatever the
    modes say.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetAdsNextCountryResponse200
    """

    return sync_detailed(
        connection_id=connection_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | GetAdsNextCountryResponse200]:
    """The countries this account could open next, ranked, and the one approve-only proposal (za-N10).

     Gated on `ads.view`. The latest reading the connection's audit stored (docs/1006 §NEXTCOUNTRY;
    refreshed at most every `cadence_days` days) — never a network call in the request. Evidence is
    FIRST-PARTY only: for the platform's own account our billing (paid, non-refunded invoices NET in USD
    and sign-ups, by billing country, `basis` `billing`); for a customer's account their product's
    upgrades and sign-ups on this connection (`basis` `product`). A candidate is a country Google can
    target that brought evidence and that no campaign reaches yet. `searches` and `cpc_micros` come from
    Google's Keyword Planner for the core campaign's keywords (the searches-weighted mid-point of the
    top-of-page bid range, account currency micros). Country `verdict`: `open` (qualifies; the best is
    proposed), `notBuying` (buying countries only, no sale), `fewSignals`, `excluded`, `noSearchVolume`,
    `noCoreKeywords`. `risks`: `signupsOnly`, `thinEvidence`, `noSearchVolume`, `cpcAboveAccount`,
    `adsNotInLocalLanguage`, `noVatRateOnFile`. `tax` (platform account only): `regime` `uk` / `eu_oss`
    / `outside` and the `rate_bps` row in force. `outcome`: `queued`, `alreadyProposed`,
    `proposalWaiting`, `campaignsOff`, `refused:adBelowGood`, `refused:collision` (with the `collisions`
    dropped), `noAdGroups`, or empty. `state` `noFirstParty` when the window holds no first-party
    evidence at all (nothing is judged); `nothingNew` when every evidenced country is already reached.
    `reading` is `null` before the first audit. The proposal is ONE pending change in the connection's
    change queue (`pending_change_id`), approve-only: never approved by the autopilot, whatever the
    modes say.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetAdsNextCountryResponse200]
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
) -> Error | GetAdsNextCountryResponse200 | None:
    """The countries this account could open next, ranked, and the one approve-only proposal (za-N10).

     Gated on `ads.view`. The latest reading the connection's audit stored (docs/1006 §NEXTCOUNTRY;
    refreshed at most every `cadence_days` days) — never a network call in the request. Evidence is
    FIRST-PARTY only: for the platform's own account our billing (paid, non-refunded invoices NET in USD
    and sign-ups, by billing country, `basis` `billing`); for a customer's account their product's
    upgrades and sign-ups on this connection (`basis` `product`). A candidate is a country Google can
    target that brought evidence and that no campaign reaches yet. `searches` and `cpc_micros` come from
    Google's Keyword Planner for the core campaign's keywords (the searches-weighted mid-point of the
    top-of-page bid range, account currency micros). Country `verdict`: `open` (qualifies; the best is
    proposed), `notBuying` (buying countries only, no sale), `fewSignals`, `excluded`, `noSearchVolume`,
    `noCoreKeywords`. `risks`: `signupsOnly`, `thinEvidence`, `noSearchVolume`, `cpcAboveAccount`,
    `adsNotInLocalLanguage`, `noVatRateOnFile`. `tax` (platform account only): `regime` `uk` / `eu_oss`
    / `outside` and the `rate_bps` row in force. `outcome`: `queued`, `alreadyProposed`,
    `proposalWaiting`, `campaignsOff`, `refused:adBelowGood`, `refused:collision` (with the `collisions`
    dropped), `noAdGroups`, or empty. `state` `noFirstParty` when the window holds no first-party
    evidence at all (nothing is judged); `nothingNew` when every evidenced country is already reached.
    `reading` is `null` before the first audit. The proposal is ONE pending change in the connection's
    change queue (`pending_change_id`), approve-only: never approved by the autopilot, whatever the
    modes say.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetAdsNextCountryResponse200
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
        )
    ).parsed
