import datetime
from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.business_metrics import BusinessMetrics
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    since: datetime.date | Unset = UNSET,
    until: datetime.date | Unset = UNSET,
    currency: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_since: str | Unset = UNSET
    if not isinstance(since, Unset):
        json_since = since.isoformat()
    params["since"] = json_since

    json_until: str | Unset = UNSET
    if not isinstance(until, Unset):
        json_until = until.isoformat()
    params["until"] = json_until

    params["currency"] = currency

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/business-metrics",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> BusinessMetrics | Error | None:
    if response.status_code == 200:
        response_200 = BusinessMetrics.from_dict(response.json())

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
) -> Response[BusinessMetrics | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    since: datetime.date | Unset = UNSET,
    until: datetime.date | Unset = UNSET,
    currency: str | Unset = UNSET,
) -> Response[BusinessMetrics | Error]:
    """MRR, ARR, churn, trials, upgrades, margin and domain volumes, by product line.

     The business in one call (`docs/21` §4). Every figure is grouped by the product-line dimension on
    the catalogue, so a line added tomorrow appears with no code change — including lines with nothing
    sold, which report zeros rather than being omitted ("nothing sold" and "not being measured" must not
    look the same). `since`/`until` bound the FLOW figures (revenue, margin, domain volumes, upgrades);
    MRR, ARR, active and trialing are as-of-now by definition, and `mrr_by_month` is what makes growth
    derivable. Rates are strings, not floats.

    Args:
        since (datetime.date | Unset):
        until (datetime.date | Unset):
        currency (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BusinessMetrics | Error]
    """

    kwargs = _get_kwargs(
        since=since,
        until=until,
        currency=currency,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    since: datetime.date | Unset = UNSET,
    until: datetime.date | Unset = UNSET,
    currency: str | Unset = UNSET,
) -> BusinessMetrics | Error | None:
    """MRR, ARR, churn, trials, upgrades, margin and domain volumes, by product line.

     The business in one call (`docs/21` §4). Every figure is grouped by the product-line dimension on
    the catalogue, so a line added tomorrow appears with no code change — including lines with nothing
    sold, which report zeros rather than being omitted ("nothing sold" and "not being measured" must not
    look the same). `since`/`until` bound the FLOW figures (revenue, margin, domain volumes, upgrades);
    MRR, ARR, active and trialing are as-of-now by definition, and `mrr_by_month` is what makes growth
    derivable. Rates are strings, not floats.

    Args:
        since (datetime.date | Unset):
        until (datetime.date | Unset):
        currency (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BusinessMetrics | Error
    """

    return sync_detailed(
        client=client,
        since=since,
        until=until,
        currency=currency,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    since: datetime.date | Unset = UNSET,
    until: datetime.date | Unset = UNSET,
    currency: str | Unset = UNSET,
) -> Response[BusinessMetrics | Error]:
    """MRR, ARR, churn, trials, upgrades, margin and domain volumes, by product line.

     The business in one call (`docs/21` §4). Every figure is grouped by the product-line dimension on
    the catalogue, so a line added tomorrow appears with no code change — including lines with nothing
    sold, which report zeros rather than being omitted ("nothing sold" and "not being measured" must not
    look the same). `since`/`until` bound the FLOW figures (revenue, margin, domain volumes, upgrades);
    MRR, ARR, active and trialing are as-of-now by definition, and `mrr_by_month` is what makes growth
    derivable. Rates are strings, not floats.

    Args:
        since (datetime.date | Unset):
        until (datetime.date | Unset):
        currency (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BusinessMetrics | Error]
    """

    kwargs = _get_kwargs(
        since=since,
        until=until,
        currency=currency,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    since: datetime.date | Unset = UNSET,
    until: datetime.date | Unset = UNSET,
    currency: str | Unset = UNSET,
) -> BusinessMetrics | Error | None:
    """MRR, ARR, churn, trials, upgrades, margin and domain volumes, by product line.

     The business in one call (`docs/21` §4). Every figure is grouped by the product-line dimension on
    the catalogue, so a line added tomorrow appears with no code change — including lines with nothing
    sold, which report zeros rather than being omitted ("nothing sold" and "not being measured" must not
    look the same). `since`/`until` bound the FLOW figures (revenue, margin, domain volumes, upgrades);
    MRR, ARR, active and trialing are as-of-now by definition, and `mrr_by_month` is what makes growth
    derivable. Rates are strings, not floats.

    Args:
        since (datetime.date | Unset):
        until (datetime.date | Unset):
        currency (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BusinessMetrics | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            since=since,
            until=until,
            currency=currency,
        )
    ).parsed
