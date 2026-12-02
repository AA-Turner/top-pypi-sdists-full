from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_account_connection import AdsAccountConnection
from ...models.ads_connection_settings_update import AdsConnectionSettingsUpdate
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
    *,
    body: AdsConnectionSettingsUpdate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/ads/connections/{connection_id}".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdsAccountConnection | Error | None:
    if response.status_code == 200:
        response_200 = AdsAccountConnection.from_dict(response.json())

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
) -> Response[AdsAccountConnection | Error]:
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
    body: AdsConnectionSettingsUpdate,
) -> Response[AdsAccountConnection | Error]:
    """The account's autopilot settings — modes, ceilings, hold, ROAS, markets, competitors.

     Gated on `ads.manage`; audit action `ads.connection_update` (metadata: what changed and, for modes,
    the classes that moved and to what). `status: paused` stops every write to the account. `modes` sets
    `off`, `approve` (the default) or `auto` per action class. Ceilings are integer minor units of the
    account's own currency; a raise that would take the enabled daily budgets past
    `daily_ceiling_minor`, or a month of them (x 30.4) past `monthly_ceiling_minor`, is refused. A plan
    rule refuses with 422 and `refusal.adsconnect.autopilotNotIncluded` / `competitorNotIncluded` /
    `languagesNotIncluded` / `badMarkets`.

    Args:
        connection_id (UUID):
        body (AdsConnectionSettingsUpdate): One connected account's autopilot settings (UI1,
            za-18). Only what is sent changes. Plan rules: `auto` in `modes`, `hold_until_sale` and
            `roas_target_pct` need autopilot (Starter and above); more than one language in `markets`
            and turning `competitor_automation` on need Pro and above. Turning a thing off is never
            refused.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsAccountConnection | Error]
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
    body: AdsConnectionSettingsUpdate,
) -> AdsAccountConnection | Error | None:
    """The account's autopilot settings — modes, ceilings, hold, ROAS, markets, competitors.

     Gated on `ads.manage`; audit action `ads.connection_update` (metadata: what changed and, for modes,
    the classes that moved and to what). `status: paused` stops every write to the account. `modes` sets
    `off`, `approve` (the default) or `auto` per action class. Ceilings are integer minor units of the
    account's own currency; a raise that would take the enabled daily budgets past
    `daily_ceiling_minor`, or a month of them (x 30.4) past `monthly_ceiling_minor`, is refused. A plan
    rule refuses with 422 and `refusal.adsconnect.autopilotNotIncluded` / `competitorNotIncluded` /
    `languagesNotIncluded` / `badMarkets`.

    Args:
        connection_id (UUID):
        body (AdsConnectionSettingsUpdate): One connected account's autopilot settings (UI1,
            za-18). Only what is sent changes. Plan rules: `auto` in `modes`, `hold_until_sale` and
            `roas_target_pct` need autopilot (Starter and above); more than one language in `markets`
            and turning `competitor_automation` on need Pro and above. Turning a thing off is never
            refused.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsAccountConnection | Error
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
    body: AdsConnectionSettingsUpdate,
) -> Response[AdsAccountConnection | Error]:
    """The account's autopilot settings — modes, ceilings, hold, ROAS, markets, competitors.

     Gated on `ads.manage`; audit action `ads.connection_update` (metadata: what changed and, for modes,
    the classes that moved and to what). `status: paused` stops every write to the account. `modes` sets
    `off`, `approve` (the default) or `auto` per action class. Ceilings are integer minor units of the
    account's own currency; a raise that would take the enabled daily budgets past
    `daily_ceiling_minor`, or a month of them (x 30.4) past `monthly_ceiling_minor`, is refused. A plan
    rule refuses with 422 and `refusal.adsconnect.autopilotNotIncluded` / `competitorNotIncluded` /
    `languagesNotIncluded` / `badMarkets`.

    Args:
        connection_id (UUID):
        body (AdsConnectionSettingsUpdate): One connected account's autopilot settings (UI1,
            za-18). Only what is sent changes. Plan rules: `auto` in `modes`, `hold_until_sale` and
            `roas_target_pct` need autopilot (Starter and above); more than one language in `markets`
            and turning `competitor_automation` on need Pro and above. Turning a thing off is never
            refused.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsAccountConnection | Error]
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
    body: AdsConnectionSettingsUpdate,
) -> AdsAccountConnection | Error | None:
    """The account's autopilot settings — modes, ceilings, hold, ROAS, markets, competitors.

     Gated on `ads.manage`; audit action `ads.connection_update` (metadata: what changed and, for modes,
    the classes that moved and to what). `status: paused` stops every write to the account. `modes` sets
    `off`, `approve` (the default) or `auto` per action class. Ceilings are integer minor units of the
    account's own currency; a raise that would take the enabled daily budgets past
    `daily_ceiling_minor`, or a month of them (x 30.4) past `monthly_ceiling_minor`, is refused. A plan
    rule refuses with 422 and `refusal.adsconnect.autopilotNotIncluded` / `competitorNotIncluded` /
    `languagesNotIncluded` / `badMarkets`.

    Args:
        connection_id (UUID):
        body (AdsConnectionSettingsUpdate): One connected account's autopilot settings (UI1,
            za-18). Only what is sent changes. Plan rules: `auto` in `modes`, `hold_until_sale` and
            `roas_target_pct` need autopilot (Starter and above); more than one language in `markets`
            and turning `competitor_automation` on need Pro and above. Turning a thing off is never
            refused.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsAccountConnection | Error
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
            body=body,
        )
    ).parsed
