from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_mrr_trend import AdminMrrTrend
from ...models.error import Error
from ...models.get_admin_mrr_trend_days import GetAdminMrrTrendDays
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    days: GetAdminMrrTrendDays | Unset = GetAdminMrrTrendDays.VALUE_30,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_days: int | Unset = UNSET
    if not isinstance(days, Unset):
        json_days = days.value

    params["days"] = json_days

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/mrr/trend",
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> AdminMrrTrend | Error | None:
    if response.status_code == 200:
        response_200 = AdminMrrTrend.from_dict(response.json())

        return response_200

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AdminMrrTrend | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    days: GetAdminMrrTrendDays | Unset = GetAdminMrrTrendDays.VALUE_30,
) -> Response[AdminMrrTrend | Error]:
    """The admin MRR per product family, one point per UTC day, for the last 30 or 90 days.

     Owner-approved build 2026-11-27 (BUILD-ADMINMRR). Once a UTC day the `GET /v1/admin/mrr/breakdown`
    body is written down per family (`engine/billing/mrr_trend.py`, a step of the Temporal acquisition
    sweep), and this reads those rows back: one series per `key` (`total`, each family key such as
    `hosting`, `tools`, `other`, and `domain_renewals`, which is outside the MRR as on the card). Never
    recomputed and never backfilled: a day before `first_day` has no point because nothing was recorded
    then. Money is integer minor units; `usd_minor`/`gbp_minor` are null for a day a currency had no
    stored rate. Staff only.

    Args:
        days (GetAdminMrrTrendDays | Unset):  Default: GetAdminMrrTrendDays.VALUE_30.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminMrrTrend | Error]
    """

    kwargs = _get_kwargs(
        days=days,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    days: GetAdminMrrTrendDays | Unset = GetAdminMrrTrendDays.VALUE_30,
) -> AdminMrrTrend | Error | None:
    """The admin MRR per product family, one point per UTC day, for the last 30 or 90 days.

     Owner-approved build 2026-11-27 (BUILD-ADMINMRR). Once a UTC day the `GET /v1/admin/mrr/breakdown`
    body is written down per family (`engine/billing/mrr_trend.py`, a step of the Temporal acquisition
    sweep), and this reads those rows back: one series per `key` (`total`, each family key such as
    `hosting`, `tools`, `other`, and `domain_renewals`, which is outside the MRR as on the card). Never
    recomputed and never backfilled: a day before `first_day` has no point because nothing was recorded
    then. Money is integer minor units; `usd_minor`/`gbp_minor` are null for a day a currency had no
    stored rate. Staff only.

    Args:
        days (GetAdminMrrTrendDays | Unset):  Default: GetAdminMrrTrendDays.VALUE_30.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminMrrTrend | Error
    """

    return sync_detailed(
        client=client,
        days=days,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    days: GetAdminMrrTrendDays | Unset = GetAdminMrrTrendDays.VALUE_30,
) -> Response[AdminMrrTrend | Error]:
    """The admin MRR per product family, one point per UTC day, for the last 30 or 90 days.

     Owner-approved build 2026-11-27 (BUILD-ADMINMRR). Once a UTC day the `GET /v1/admin/mrr/breakdown`
    body is written down per family (`engine/billing/mrr_trend.py`, a step of the Temporal acquisition
    sweep), and this reads those rows back: one series per `key` (`total`, each family key such as
    `hosting`, `tools`, `other`, and `domain_renewals`, which is outside the MRR as on the card). Never
    recomputed and never backfilled: a day before `first_day` has no point because nothing was recorded
    then. Money is integer minor units; `usd_minor`/`gbp_minor` are null for a day a currency had no
    stored rate. Staff only.

    Args:
        days (GetAdminMrrTrendDays | Unset):  Default: GetAdminMrrTrendDays.VALUE_30.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminMrrTrend | Error]
    """

    kwargs = _get_kwargs(
        days=days,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    days: GetAdminMrrTrendDays | Unset = GetAdminMrrTrendDays.VALUE_30,
) -> AdminMrrTrend | Error | None:
    """The admin MRR per product family, one point per UTC day, for the last 30 or 90 days.

     Owner-approved build 2026-11-27 (BUILD-ADMINMRR). Once a UTC day the `GET /v1/admin/mrr/breakdown`
    body is written down per family (`engine/billing/mrr_trend.py`, a step of the Temporal acquisition
    sweep), and this reads those rows back: one series per `key` (`total`, each family key such as
    `hosting`, `tools`, `other`, and `domain_renewals`, which is outside the MRR as on the card). Never
    recomputed and never backfilled: a day before `first_day` has no point because nothing was recorded
    then. Money is integer minor units; `usd_minor`/`gbp_minor` are null for a day a currency had no
    stored rate. Staff only.

    Args:
        days (GetAdminMrrTrendDays | Unset):  Default: GetAdminMrrTrendDays.VALUE_30.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminMrrTrend | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            days=days,
        )
    ).parsed
