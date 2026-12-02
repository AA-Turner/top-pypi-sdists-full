from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.tax_filing_calendar import TaxFilingCalendar
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/accounting/tax/calendar",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | TaxFilingCalendar | None:
    if response.status_code == 200:
        response_200 = TaxFilingCalendar.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | TaxFilingCalendar]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | TaxFilingCalendar]:
    """The tax filing calendar - every UK VAT and EU OSS return we owe (staff).

     Periods and due dates are GENERATED from each obligation's cadence, never typed per year: UK VAT
    quarterly (a short first period 01-31 Oct 2026, then quarters ending Jan/Apr/Jul/Oct, due one month
    and seven days after), EU non-Union OSS quarterly (due the last day of the following month). Each
    row carries its status (`due` = period still running, `ready`, `overdue`, `filed` with the filing
    and its reference), the reminder dates, and the reminders already sent to the owner by e-mail and
    Telegram (schedule `zinn-tax-filing-reminders`, daily 09:00 UTC). Newest due date first.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TaxFilingCalendar]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | TaxFilingCalendar | None:
    """The tax filing calendar - every UK VAT and EU OSS return we owe (staff).

     Periods and due dates are GENERATED from each obligation's cadence, never typed per year: UK VAT
    quarterly (a short first period 01-31 Oct 2026, then quarters ending Jan/Apr/Jul/Oct, due one month
    and seven days after), EU non-Union OSS quarterly (due the last day of the following month). Each
    row carries its status (`due` = period still running, `ready`, `overdue`, `filed` with the filing
    and its reference), the reminder dates, and the reminders already sent to the owner by e-mail and
    Telegram (schedule `zinn-tax-filing-reminders`, daily 09:00 UTC). Newest due date first.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TaxFilingCalendar
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | TaxFilingCalendar]:
    """The tax filing calendar - every UK VAT and EU OSS return we owe (staff).

     Periods and due dates are GENERATED from each obligation's cadence, never typed per year: UK VAT
    quarterly (a short first period 01-31 Oct 2026, then quarters ending Jan/Apr/Jul/Oct, due one month
    and seven days after), EU non-Union OSS quarterly (due the last day of the following month). Each
    row carries its status (`due` = period still running, `ready`, `overdue`, `filed` with the filing
    and its reference), the reminder dates, and the reminders already sent to the owner by e-mail and
    Telegram (schedule `zinn-tax-filing-reminders`, daily 09:00 UTC). Newest due date first.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TaxFilingCalendar]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | TaxFilingCalendar | None:
    """The tax filing calendar - every UK VAT and EU OSS return we owe (staff).

     Periods and due dates are GENERATED from each obligation's cadence, never typed per year: UK VAT
    quarterly (a short first period 01-31 Oct 2026, then quarters ending Jan/Apr/Jul/Oct, due one month
    and seven days after), EU non-Union OSS quarterly (due the last day of the following month). Each
    row carries its status (`due` = period still running, `ready`, `overdue`, `filed` with the filing
    and its reference), the reminder dates, and the reminders already sent to the owner by e-mail and
    Telegram (schedule `zinn-tax-filing-reminders`, daily 09:00 UTC). Newest due date first.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TaxFilingCalendar
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
