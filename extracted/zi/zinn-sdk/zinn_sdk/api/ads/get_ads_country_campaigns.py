from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.get_ads_country_campaigns_response_200 import GetAdsCountryCampaignsResponse200
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ads/connections/{connection_id}/country-campaigns".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | GetAdsCountryCampaignsResponse200 | None:
    if response.status_code == 200:
        response_200 = GetAdsCountryCampaignsResponse200.from_dict(response.json())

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
) -> Response[Error | GetAdsCountryCampaignsResponse200]:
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
) -> Response[Error | GetAdsCountryCampaignsResponse200]:
    """A customer's country campaigns, and the converting countries without one (za-75).

     Gated on `ads.view`. Read from the reading the connection's daily job keeps (docs/1006 COUNTRYCAMP),
    never a network call in the request; READ ONLY — the build (za-105), the split (za-179) and the
    budget raise (za-144) keep their own gates. `campaigns`: every enabled campaign whose only location
    is one country, with its 7-day budget, share of impressions lost to budget, spend, conversions and
    cost per conversion, who built it (`autopilot` — an applied new-country or country-split change,
    `change_id` — or `you`), and what happened about its budget (`budget_flag`, za-142: `raised`,
    `suggested`, `ceiling`, `recent`, `flagged`); `held_by_budget` from 50% lost to budget. `countries`:
    every country that converted in the last 30 days inside campaigns that are not its own, against the
    customer's trigger (`trigger`, set with `PATCH /v1/ads/connections/{id}`): `standing` is `proposed`
    (a change waits for approval), `ready` (meets the trigger; the next audit proposes it), `watching`
    (not yet), `monthly_limit`, `excluded` (the account excludes the country) or `off` (new-country
    campaigns or the Campaigns mode are off). `state` is `held`, `ready`, `ok` or `none` (no reading
    yet, or nothing to watch). Money in micros of the account currency. The house account answers
    `state: none`.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetAdsCountryCampaignsResponse200]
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
) -> Error | GetAdsCountryCampaignsResponse200 | None:
    """A customer's country campaigns, and the converting countries without one (za-75).

     Gated on `ads.view`. Read from the reading the connection's daily job keeps (docs/1006 COUNTRYCAMP),
    never a network call in the request; READ ONLY — the build (za-105), the split (za-179) and the
    budget raise (za-144) keep their own gates. `campaigns`: every enabled campaign whose only location
    is one country, with its 7-day budget, share of impressions lost to budget, spend, conversions and
    cost per conversion, who built it (`autopilot` — an applied new-country or country-split change,
    `change_id` — or `you`), and what happened about its budget (`budget_flag`, za-142: `raised`,
    `suggested`, `ceiling`, `recent`, `flagged`); `held_by_budget` from 50% lost to budget. `countries`:
    every country that converted in the last 30 days inside campaigns that are not its own, against the
    customer's trigger (`trigger`, set with `PATCH /v1/ads/connections/{id}`): `standing` is `proposed`
    (a change waits for approval), `ready` (meets the trigger; the next audit proposes it), `watching`
    (not yet), `monthly_limit`, `excluded` (the account excludes the country) or `off` (new-country
    campaigns or the Campaigns mode are off). `state` is `held`, `ready`, `ok` or `none` (no reading
    yet, or nothing to watch). Money in micros of the account currency. The house account answers
    `state: none`.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetAdsCountryCampaignsResponse200
    """

    return sync_detailed(
        connection_id=connection_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | GetAdsCountryCampaignsResponse200]:
    """A customer's country campaigns, and the converting countries without one (za-75).

     Gated on `ads.view`. Read from the reading the connection's daily job keeps (docs/1006 COUNTRYCAMP),
    never a network call in the request; READ ONLY — the build (za-105), the split (za-179) and the
    budget raise (za-144) keep their own gates. `campaigns`: every enabled campaign whose only location
    is one country, with its 7-day budget, share of impressions lost to budget, spend, conversions and
    cost per conversion, who built it (`autopilot` — an applied new-country or country-split change,
    `change_id` — or `you`), and what happened about its budget (`budget_flag`, za-142: `raised`,
    `suggested`, `ceiling`, `recent`, `flagged`); `held_by_budget` from 50% lost to budget. `countries`:
    every country that converted in the last 30 days inside campaigns that are not its own, against the
    customer's trigger (`trigger`, set with `PATCH /v1/ads/connections/{id}`): `standing` is `proposed`
    (a change waits for approval), `ready` (meets the trigger; the next audit proposes it), `watching`
    (not yet), `monthly_limit`, `excluded` (the account excludes the country) or `off` (new-country
    campaigns or the Campaigns mode are off). `state` is `held`, `ready`, `ok` or `none` (no reading
    yet, or nothing to watch). Money in micros of the account currency. The house account answers
    `state: none`.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetAdsCountryCampaignsResponse200]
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
) -> Error | GetAdsCountryCampaignsResponse200 | None:
    """A customer's country campaigns, and the converting countries without one (za-75).

     Gated on `ads.view`. Read from the reading the connection's daily job keeps (docs/1006 COUNTRYCAMP),
    never a network call in the request; READ ONLY — the build (za-105), the split (za-179) and the
    budget raise (za-144) keep their own gates. `campaigns`: every enabled campaign whose only location
    is one country, with its 7-day budget, share of impressions lost to budget, spend, conversions and
    cost per conversion, who built it (`autopilot` — an applied new-country or country-split change,
    `change_id` — or `you`), and what happened about its budget (`budget_flag`, za-142: `raised`,
    `suggested`, `ceiling`, `recent`, `flagged`); `held_by_budget` from 50% lost to budget. `countries`:
    every country that converted in the last 30 days inside campaigns that are not its own, against the
    customer's trigger (`trigger`, set with `PATCH /v1/ads/connections/{id}`): `standing` is `proposed`
    (a change waits for approval), `ready` (meets the trigger; the next audit proposes it), `watching`
    (not yet), `monthly_limit`, `excluded` (the account excludes the country) or `off` (new-country
    campaigns or the Campaigns mode are off). `state` is `held`, `ready`, `ok` or `none` (no reading
    yet, or nothing to watch). Money in micros of the account currency. The house account answers
    `state: none`.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetAdsCountryCampaignsResponse200
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
        )
    ).parsed
