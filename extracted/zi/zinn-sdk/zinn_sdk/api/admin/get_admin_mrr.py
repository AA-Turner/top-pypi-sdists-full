from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_mrr import AdminMrr
from ...models.error import Error
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/mrr",
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> AdminMrr | Error | None:
    if response.status_code == 200:
        response_200 = AdminMrr.from_dict(response.json())

        return response_200

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[AdminMrr | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdminMrr | Error]:
    """THE monthly recurring revenue — one net total in USD and GBP, with its breakdown.

     Owner ruling 2026-11-25 (DAY-0024). One definition (`engine/billing/mrr.py`): active, priced, non-
    comped subscriptions outside a free period, plus scheduled recurring charges, plus the renewal of
    every registered, auto-renewing, paid-up domain (DAY-0882, at the renewal sweep's net price, yearly
    divided by 12), on organisations in good standing; past-due subscriptions and paying ones on
    suspended or closed organisations are left out and reported in `overdue`; $0 plans, trials and our
    own, staff and test organisations are left out. Each price is normalised to a month and converted at
    the stored FX rates (`fx_fetched_at`). Money is integer minor units, net of tax.
    `usd_minor`/`gbp_minor` are null, with `missing_rates` naming why, when a currency has no stored
    rate. The admin Overview and Business screens both read this endpoint. Cached for every staff caller
    (`engine/billing/mrr_cache.py`): computed at most once a minute, a stale body served while one
    request recomputes; `as_of` is when it was computed.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminMrr | Error]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> AdminMrr | Error | None:
    """THE monthly recurring revenue — one net total in USD and GBP, with its breakdown.

     Owner ruling 2026-11-25 (DAY-0024). One definition (`engine/billing/mrr.py`): active, priced, non-
    comped subscriptions outside a free period, plus scheduled recurring charges, plus the renewal of
    every registered, auto-renewing, paid-up domain (DAY-0882, at the renewal sweep's net price, yearly
    divided by 12), on organisations in good standing; past-due subscriptions and paying ones on
    suspended or closed organisations are left out and reported in `overdue`; $0 plans, trials and our
    own, staff and test organisations are left out. Each price is normalised to a month and converted at
    the stored FX rates (`fx_fetched_at`). Money is integer minor units, net of tax.
    `usd_minor`/`gbp_minor` are null, with `missing_rates` naming why, when a currency has no stored
    rate. The admin Overview and Business screens both read this endpoint. Cached for every staff caller
    (`engine/billing/mrr_cache.py`): computed at most once a minute, a stale body served while one
    request recomputes; `as_of` is when it was computed.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminMrr | Error
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdminMrr | Error]:
    """THE monthly recurring revenue — one net total in USD and GBP, with its breakdown.

     Owner ruling 2026-11-25 (DAY-0024). One definition (`engine/billing/mrr.py`): active, priced, non-
    comped subscriptions outside a free period, plus scheduled recurring charges, plus the renewal of
    every registered, auto-renewing, paid-up domain (DAY-0882, at the renewal sweep's net price, yearly
    divided by 12), on organisations in good standing; past-due subscriptions and paying ones on
    suspended or closed organisations are left out and reported in `overdue`; $0 plans, trials and our
    own, staff and test organisations are left out. Each price is normalised to a month and converted at
    the stored FX rates (`fx_fetched_at`). Money is integer minor units, net of tax.
    `usd_minor`/`gbp_minor` are null, with `missing_rates` naming why, when a currency has no stored
    rate. The admin Overview and Business screens both read this endpoint. Cached for every staff caller
    (`engine/billing/mrr_cache.py`): computed at most once a minute, a stale body served while one
    request recomputes; `as_of` is when it was computed.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminMrr | Error]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> AdminMrr | Error | None:
    """THE monthly recurring revenue — one net total in USD and GBP, with its breakdown.

     Owner ruling 2026-11-25 (DAY-0024). One definition (`engine/billing/mrr.py`): active, priced, non-
    comped subscriptions outside a free period, plus scheduled recurring charges, plus the renewal of
    every registered, auto-renewing, paid-up domain (DAY-0882, at the renewal sweep's net price, yearly
    divided by 12), on organisations in good standing; past-due subscriptions and paying ones on
    suspended or closed organisations are left out and reported in `overdue`; $0 plans, trials and our
    own, staff and test organisations are left out. Each price is normalised to a month and converted at
    the stored FX rates (`fx_fetched_at`). Money is integer minor units, net of tax.
    `usd_minor`/`gbp_minor` are null, with `missing_rates` naming why, when a currency has no stored
    rate. The admin Overview and Business screens both read this endpoint. Cached for every staff caller
    (`engine/billing/mrr_cache.py`): computed at most once a minute, a stale body served while one
    request recomputes; `as_of` is when it was computed.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminMrr | Error
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
