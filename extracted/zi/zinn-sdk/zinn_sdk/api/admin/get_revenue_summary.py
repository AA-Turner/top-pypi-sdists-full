import datetime
from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.revenue_summary import RevenueSummary
from ...types import UNSET, Response


def _get_kwargs(
    *,
    from_: datetime.date,
    to: datetime.date,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_from_ = from_.isoformat()
    params["from"] = json_from_

    json_to = to.isoformat()
    params["to"] = json_to

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/accounting/revenue",
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | RevenueSummary | None:
    if response.status_code == 200:
        response_200 = RevenueSummary.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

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
) -> Response[Error | RevenueSummary]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    from_: datetime.date,
    to: datetime.date,
) -> Response[Error | RevenueSummary]:
    """Recognised and deferred revenue for a period (staff).

     docs/34 §5.1's revenue summary. **Recognised** is what was *earned* in the period; **deferred
    closing** is what has been invoiced and is not yet earned at the period's end — a liability, and the
    reason this report exists.

    **Owner ruling, 2026-08-02:** revenue on a term paid up front is deferred and released monthly (FRS
    102 §23). A three-year domain registration billed today is one month of revenue and thirty-five
    months of deferred income, not a year of profit brought forward.

    ⛔ **The period filters by RECOGNITION month, not issue date.** Filtering by issue date would
    reproduce exactly the cash-basis figure the ruling rejects. The deferred balance counts every
    scheduled month after the period end, however far out.

    Amounts are integer minor units. The headline figures are USD at each document's **own** captured FX
    rate, so a closed period reports the same number for ever; `by_currency` carries the untranslated
    totals beside their ISO codes. Requires staff + `billing.invoice.manage`, and every read is audit-
    logged.

    Args:
        from_ (datetime.date):
        to (datetime.date):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RevenueSummary]
    """

    kwargs = _get_kwargs(
        from_=from_,
        to=to,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    from_: datetime.date,
    to: datetime.date,
) -> Error | RevenueSummary | None:
    """Recognised and deferred revenue for a period (staff).

     docs/34 §5.1's revenue summary. **Recognised** is what was *earned* in the period; **deferred
    closing** is what has been invoiced and is not yet earned at the period's end — a liability, and the
    reason this report exists.

    **Owner ruling, 2026-08-02:** revenue on a term paid up front is deferred and released monthly (FRS
    102 §23). A three-year domain registration billed today is one month of revenue and thirty-five
    months of deferred income, not a year of profit brought forward.

    ⛔ **The period filters by RECOGNITION month, not issue date.** Filtering by issue date would
    reproduce exactly the cash-basis figure the ruling rejects. The deferred balance counts every
    scheduled month after the period end, however far out.

    Amounts are integer minor units. The headline figures are USD at each document's **own** captured FX
    rate, so a closed period reports the same number for ever; `by_currency` carries the untranslated
    totals beside their ISO codes. Requires staff + `billing.invoice.manage`, and every read is audit-
    logged.

    Args:
        from_ (datetime.date):
        to (datetime.date):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RevenueSummary
    """

    return sync_detailed(
        client=client,
        from_=from_,
        to=to,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    from_: datetime.date,
    to: datetime.date,
) -> Response[Error | RevenueSummary]:
    """Recognised and deferred revenue for a period (staff).

     docs/34 §5.1's revenue summary. **Recognised** is what was *earned* in the period; **deferred
    closing** is what has been invoiced and is not yet earned at the period's end — a liability, and the
    reason this report exists.

    **Owner ruling, 2026-08-02:** revenue on a term paid up front is deferred and released monthly (FRS
    102 §23). A three-year domain registration billed today is one month of revenue and thirty-five
    months of deferred income, not a year of profit brought forward.

    ⛔ **The period filters by RECOGNITION month, not issue date.** Filtering by issue date would
    reproduce exactly the cash-basis figure the ruling rejects. The deferred balance counts every
    scheduled month after the period end, however far out.

    Amounts are integer minor units. The headline figures are USD at each document's **own** captured FX
    rate, so a closed period reports the same number for ever; `by_currency` carries the untranslated
    totals beside their ISO codes. Requires staff + `billing.invoice.manage`, and every read is audit-
    logged.

    Args:
        from_ (datetime.date):
        to (datetime.date):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RevenueSummary]
    """

    kwargs = _get_kwargs(
        from_=from_,
        to=to,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    from_: datetime.date,
    to: datetime.date,
) -> Error | RevenueSummary | None:
    """Recognised and deferred revenue for a period (staff).

     docs/34 §5.1's revenue summary. **Recognised** is what was *earned* in the period; **deferred
    closing** is what has been invoiced and is not yet earned at the period's end — a liability, and the
    reason this report exists.

    **Owner ruling, 2026-08-02:** revenue on a term paid up front is deferred and released monthly (FRS
    102 §23). A three-year domain registration billed today is one month of revenue and thirty-five
    months of deferred income, not a year of profit brought forward.

    ⛔ **The period filters by RECOGNITION month, not issue date.** Filtering by issue date would
    reproduce exactly the cash-basis figure the ruling rejects. The deferred balance counts every
    scheduled month after the period end, however far out.

    Amounts are integer minor units. The headline figures are USD at each document's **own** captured FX
    rate, so a closed period reports the same number for ever; `by_currency` carries the untranslated
    totals beside their ISO codes. Requires staff + `billing.invoice.manage`, and every read is audit-
    logged.

    Args:
        from_ (datetime.date):
        to (datetime.date):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RevenueSummary
    """

    return (
        await asyncio_detailed(
            client=client,
            from_=from_,
            to=to,
        )
    ).parsed
