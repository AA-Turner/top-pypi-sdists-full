from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_signal_values import AdsSignalValues
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ads/connections/{connection_id}/signal-values".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdsSignalValues | Error | None:
    if response.status_code == 200:
        response_200 = AdsSignalValues.from_dict(response.json())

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
) -> Response[AdsSignalValues | Error]:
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
) -> Response[AdsSignalValues | Error]:
    """What one sign-up and one activation are worth, measured, and what the network counts.

     Gated on `ads.view` (docs/1006 §34, za-155). For each signal (`signup` = sign-ups, trials and leads;
    `activation`): the measured chance one becomes a paid customer (`measured_bp`, over the signals of
    the last `window_days` that are past the account's `wait_days`, joined to a sale by e-mail hash,
    click id or checkout reference; a signal with nothing to join on is counted in `unjoined` and left
    out), the business type's default (`prior_bp`), the blend of the two with `prior_weight` pseudo-
    signals (`blended_bp`), the average first sale (`revenue_minor`, account currency, at the value
    sales are uploaded with), the value they give (`value_minor`), what the network's conversion action
    counts now (`network_minor`) and the `status` of the last daily run: `sent`, `queued` (waits for
    approval, `change_id`), `unchanged` (within `change_pct`), `refused`, `failed`, `off`, `no_action`,
    `no_revenue`, `unsupported` (only Google Ads takes the value), `unreadable`, or `not_measured`
    before the first run. Reads stored rows only; no network call.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsSignalValues | Error]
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
) -> AdsSignalValues | Error | None:
    """What one sign-up and one activation are worth, measured, and what the network counts.

     Gated on `ads.view` (docs/1006 §34, za-155). For each signal (`signup` = sign-ups, trials and leads;
    `activation`): the measured chance one becomes a paid customer (`measured_bp`, over the signals of
    the last `window_days` that are past the account's `wait_days`, joined to a sale by e-mail hash,
    click id or checkout reference; a signal with nothing to join on is counted in `unjoined` and left
    out), the business type's default (`prior_bp`), the blend of the two with `prior_weight` pseudo-
    signals (`blended_bp`), the average first sale (`revenue_minor`, account currency, at the value
    sales are uploaded with), the value they give (`value_minor`), what the network's conversion action
    counts now (`network_minor`) and the `status` of the last daily run: `sent`, `queued` (waits for
    approval, `change_id`), `unchanged` (within `change_pct`), `refused`, `failed`, `off`, `no_action`,
    `no_revenue`, `unsupported` (only Google Ads takes the value), `unreadable`, or `not_measured`
    before the first run. Reads stored rows only; no network call.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsSignalValues | Error
    """

    return sync_detailed(
        connection_id=connection_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdsSignalValues | Error]:
    """What one sign-up and one activation are worth, measured, and what the network counts.

     Gated on `ads.view` (docs/1006 §34, za-155). For each signal (`signup` = sign-ups, trials and leads;
    `activation`): the measured chance one becomes a paid customer (`measured_bp`, over the signals of
    the last `window_days` that are past the account's `wait_days`, joined to a sale by e-mail hash,
    click id or checkout reference; a signal with nothing to join on is counted in `unjoined` and left
    out), the business type's default (`prior_bp`), the blend of the two with `prior_weight` pseudo-
    signals (`blended_bp`), the average first sale (`revenue_minor`, account currency, at the value
    sales are uploaded with), the value they give (`value_minor`), what the network's conversion action
    counts now (`network_minor`) and the `status` of the last daily run: `sent`, `queued` (waits for
    approval, `change_id`), `unchanged` (within `change_pct`), `refused`, `failed`, `off`, `no_action`,
    `no_revenue`, `unsupported` (only Google Ads takes the value), `unreadable`, or `not_measured`
    before the first run. Reads stored rows only; no network call.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsSignalValues | Error]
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
) -> AdsSignalValues | Error | None:
    """What one sign-up and one activation are worth, measured, and what the network counts.

     Gated on `ads.view` (docs/1006 §34, za-155). For each signal (`signup` = sign-ups, trials and leads;
    `activation`): the measured chance one becomes a paid customer (`measured_bp`, over the signals of
    the last `window_days` that are past the account's `wait_days`, joined to a sale by e-mail hash,
    click id or checkout reference; a signal with nothing to join on is counted in `unjoined` and left
    out), the business type's default (`prior_bp`), the blend of the two with `prior_weight` pseudo-
    signals (`blended_bp`), the average first sale (`revenue_minor`, account currency, at the value
    sales are uploaded with), the value they give (`value_minor`), what the network's conversion action
    counts now (`network_minor`) and the `status` of the last daily run: `sent`, `queued` (waits for
    approval, `change_id`), `unchanged` (within `change_pct`), `refused`, `failed`, `off`, `no_action`,
    `no_revenue`, `unsupported` (only Google Ads takes the value), `unreadable`, or `not_measured`
    before the first run. Reads stored rows only; no network call.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsSignalValues | Error
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
        )
    ).parsed
