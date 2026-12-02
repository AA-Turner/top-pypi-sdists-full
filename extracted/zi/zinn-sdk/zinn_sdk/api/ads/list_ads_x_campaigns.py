from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_ads_x_campaigns_response_200 import ListAdsXCampaignsResponse200
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ads/connections/{connection_id}/x/campaigns".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListAdsXCampaignsResponse200 | None:
    if response.status_code == 200:
        response_200 = ListAdsXCampaignsResponse200.from_dict(response.json())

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
) -> Response[Error | ListAdsXCampaignsResponse200]:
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
) -> Response[Error | ListAdsXCampaignsResponse200]:
    """An X Ads account's campaigns with their daily and total budgets and 7-day spend (za-43).

     Gated on `ads.view`. Read from X now (docs/1006 §35 "Budgets"): one row per campaign with its
    status, currency, daily and total budget (micros of the account currency, `null` when the campaign
    has none) and its spend over the last `days` days. `sandbox` is true for an X sandbox account. `422
    xBudgetsXOnly` for a connection that is not X, `422 xReadFailed` when X did not answer (try again),
    `422 needsReconnect` when X refused the token. An `xReadFailed` refusal carries `error.failure`
    (§2.57 `VendorFailure`): `provider_outage` with X's status board for a 5xx, a rate limit or no
    answer, `credential_problem` with X's billing door for a 402, `our_fault` for any other 4xx or our
    own deadline. `needsReconnect` (401/403, or X's token codes on a 400) carries none: its remedy is
    "connect it again", which the refusal says.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListAdsXCampaignsResponse200]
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
) -> Error | ListAdsXCampaignsResponse200 | None:
    """An X Ads account's campaigns with their daily and total budgets and 7-day spend (za-43).

     Gated on `ads.view`. Read from X now (docs/1006 §35 "Budgets"): one row per campaign with its
    status, currency, daily and total budget (micros of the account currency, `null` when the campaign
    has none) and its spend over the last `days` days. `sandbox` is true for an X sandbox account. `422
    xBudgetsXOnly` for a connection that is not X, `422 xReadFailed` when X did not answer (try again),
    `422 needsReconnect` when X refused the token. An `xReadFailed` refusal carries `error.failure`
    (§2.57 `VendorFailure`): `provider_outage` with X's status board for a 5xx, a rate limit or no
    answer, `credential_problem` with X's billing door for a 402, `our_fault` for any other 4xx or our
    own deadline. `needsReconnect` (401/403, or X's token codes on a 400) carries none: its remedy is
    "connect it again", which the refusal says.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListAdsXCampaignsResponse200
    """

    return sync_detailed(
        connection_id=connection_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ListAdsXCampaignsResponse200]:
    """An X Ads account's campaigns with their daily and total budgets and 7-day spend (za-43).

     Gated on `ads.view`. Read from X now (docs/1006 §35 "Budgets"): one row per campaign with its
    status, currency, daily and total budget (micros of the account currency, `null` when the campaign
    has none) and its spend over the last `days` days. `sandbox` is true for an X sandbox account. `422
    xBudgetsXOnly` for a connection that is not X, `422 xReadFailed` when X did not answer (try again),
    `422 needsReconnect` when X refused the token. An `xReadFailed` refusal carries `error.failure`
    (§2.57 `VendorFailure`): `provider_outage` with X's status board for a 5xx, a rate limit or no
    answer, `credential_problem` with X's billing door for a 402, `our_fault` for any other 4xx or our
    own deadline. `needsReconnect` (401/403, or X's token codes on a 400) carries none: its remedy is
    "connect it again", which the refusal says.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListAdsXCampaignsResponse200]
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
) -> Error | ListAdsXCampaignsResponse200 | None:
    """An X Ads account's campaigns with their daily and total budgets and 7-day spend (za-43).

     Gated on `ads.view`. Read from X now (docs/1006 §35 "Budgets"): one row per campaign with its
    status, currency, daily and total budget (micros of the account currency, `null` when the campaign
    has none) and its spend over the last `days` days. `sandbox` is true for an X sandbox account. `422
    xBudgetsXOnly` for a connection that is not X, `422 xReadFailed` when X did not answer (try again),
    `422 needsReconnect` when X refused the token. An `xReadFailed` refusal carries `error.failure`
    (§2.57 `VendorFailure`): `provider_outage` with X's status board for a 5xx, a rate limit or no
    answer, `credential_problem` with X's billing door for a 402, `our_fault` for any other 4xx or our
    own deadline. `needsReconnect` (401/403, or X's token codes on a 400) carries none: its remedy is
    "connect it again", which the refusal says.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListAdsXCampaignsResponse200
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
        )
    ).parsed
