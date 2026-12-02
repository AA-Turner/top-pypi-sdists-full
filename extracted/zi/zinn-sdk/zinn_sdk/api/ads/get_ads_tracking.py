from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_tracking import AdsTracking
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ads/connections/{connection_id}/tracking".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> AdsTracking | Error | None:
    if response.status_code == 200:
        response_200 = AdsTracking.from_dict(response.json())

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[AdsTracking | Error]:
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
) -> Response[AdsTracking | Error]:
    """The account's tracking truth check, confidence gate, fix assistant and recovery.

     Gated on `ads.view`. Real outcomes from the customer's own source (the events API below, a connected
    store, plugin or CRM) against what the network credited over the settled days (`thresholds.days`,
    the newest `thresholds.processing_days` excluded). `latest.status` `gap` (more than
    `thresholds.gap_pct` apart, either direction) or `unreadable` (the network's count could not be read
    — never a pass) sets `hold`: the autopilot judges, cuts and pauses nothing on the network's counts
    until a check says `ok` again. `latest.diagnoses` are the fix assistant's findings as codes +
    figures (the dashboard words them). `latest.recovered` / `credited_after` are the before/after of
    the missed- conversion recovery. `fix_offer` is the paid "Fix it for me" add-on priced from the
    catalogue, or null when it is not offered. A ChatGPT Ads account (za-320) is checked too: its
    credits are read through OpenAI's `POST /conversions/insights` (goal conversions by conversion date;
    a too-big answer is split by date range, never capped), and as it takes no upload from us its
    `latest.recovery.refused` is `uploadNotSupported`. Every other network is a `422`
    `refusal.adsconnect.platformNotSupported` (FIX-189); ChatGPT Ads also gets that `422` from the
    upload-side routes (profit values, conversion setup, CRM, product and checkout sources). Its
    `refusal.params.networks` names the networks the refusing route serves (registry labels, comma-
    joined: "Google Ads, Microsoft Advertising" on an upload route, plus "ChatGPT Ads" on a truth-check
    route).

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsTracking | Error]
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
) -> AdsTracking | Error | None:
    """The account's tracking truth check, confidence gate, fix assistant and recovery.

     Gated on `ads.view`. Real outcomes from the customer's own source (the events API below, a connected
    store, plugin or CRM) against what the network credited over the settled days (`thresholds.days`,
    the newest `thresholds.processing_days` excluded). `latest.status` `gap` (more than
    `thresholds.gap_pct` apart, either direction) or `unreadable` (the network's count could not be read
    — never a pass) sets `hold`: the autopilot judges, cuts and pauses nothing on the network's counts
    until a check says `ok` again. `latest.diagnoses` are the fix assistant's findings as codes +
    figures (the dashboard words them). `latest.recovered` / `credited_after` are the before/after of
    the missed- conversion recovery. `fix_offer` is the paid "Fix it for me" add-on priced from the
    catalogue, or null when it is not offered. A ChatGPT Ads account (za-320) is checked too: its
    credits are read through OpenAI's `POST /conversions/insights` (goal conversions by conversion date;
    a too-big answer is split by date range, never capped), and as it takes no upload from us its
    `latest.recovery.refused` is `uploadNotSupported`. Every other network is a `422`
    `refusal.adsconnect.platformNotSupported` (FIX-189); ChatGPT Ads also gets that `422` from the
    upload-side routes (profit values, conversion setup, CRM, product and checkout sources). Its
    `refusal.params.networks` names the networks the refusing route serves (registry labels, comma-
    joined: "Google Ads, Microsoft Advertising" on an upload route, plus "ChatGPT Ads" on a truth-check
    route).

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsTracking | Error
    """

    return sync_detailed(
        connection_id=connection_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdsTracking | Error]:
    """The account's tracking truth check, confidence gate, fix assistant and recovery.

     Gated on `ads.view`. Real outcomes from the customer's own source (the events API below, a connected
    store, plugin or CRM) against what the network credited over the settled days (`thresholds.days`,
    the newest `thresholds.processing_days` excluded). `latest.status` `gap` (more than
    `thresholds.gap_pct` apart, either direction) or `unreadable` (the network's count could not be read
    — never a pass) sets `hold`: the autopilot judges, cuts and pauses nothing on the network's counts
    until a check says `ok` again. `latest.diagnoses` are the fix assistant's findings as codes +
    figures (the dashboard words them). `latest.recovered` / `credited_after` are the before/after of
    the missed- conversion recovery. `fix_offer` is the paid "Fix it for me" add-on priced from the
    catalogue, or null when it is not offered. A ChatGPT Ads account (za-320) is checked too: its
    credits are read through OpenAI's `POST /conversions/insights` (goal conversions by conversion date;
    a too-big answer is split by date range, never capped), and as it takes no upload from us its
    `latest.recovery.refused` is `uploadNotSupported`. Every other network is a `422`
    `refusal.adsconnect.platformNotSupported` (FIX-189); ChatGPT Ads also gets that `422` from the
    upload-side routes (profit values, conversion setup, CRM, product and checkout sources). Its
    `refusal.params.networks` names the networks the refusing route serves (registry labels, comma-
    joined: "Google Ads, Microsoft Advertising" on an upload route, plus "ChatGPT Ads" on a truth-check
    route).

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsTracking | Error]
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
) -> AdsTracking | Error | None:
    """The account's tracking truth check, confidence gate, fix assistant and recovery.

     Gated on `ads.view`. Real outcomes from the customer's own source (the events API below, a connected
    store, plugin or CRM) against what the network credited over the settled days (`thresholds.days`,
    the newest `thresholds.processing_days` excluded). `latest.status` `gap` (more than
    `thresholds.gap_pct` apart, either direction) or `unreadable` (the network's count could not be read
    — never a pass) sets `hold`: the autopilot judges, cuts and pauses nothing on the network's counts
    until a check says `ok` again. `latest.diagnoses` are the fix assistant's findings as codes +
    figures (the dashboard words them). `latest.recovered` / `credited_after` are the before/after of
    the missed- conversion recovery. `fix_offer` is the paid "Fix it for me" add-on priced from the
    catalogue, or null when it is not offered. A ChatGPT Ads account (za-320) is checked too: its
    credits are read through OpenAI's `POST /conversions/insights` (goal conversions by conversion date;
    a too-big answer is split by date range, never capped), and as it takes no upload from us its
    `latest.recovery.refused` is `uploadNotSupported`. Every other network is a `422`
    `refusal.adsconnect.platformNotSupported` (FIX-189); ChatGPT Ads also gets that `422` from the
    upload-side routes (profit values, conversion setup, CRM, product and checkout sources). Its
    `refusal.params.networks` names the networks the refusing route serves (registry labels, comma-
    joined: "Google Ads, Microsoft Advertising" on an upload route, plus "ChatGPT Ads" on a truth-check
    route).

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsTracking | Error
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
        )
    ).parsed
