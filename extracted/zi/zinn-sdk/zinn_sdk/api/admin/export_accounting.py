import datetime
from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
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
        "url": "/v1/admin/accounting/export",
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | str | None:
    if response.status_code == 200:
        response_200 = response.text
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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | str]:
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
) -> Response[Error | str]:
    """Download the period accounting CSV (staff).

     The file a bookkeeper does the period's books from (docs/34 §5.2): every invoice, credit note,
    payment and refund issued in the range, with the **gateway fees** and the FX rates that were used.
    Requires staff + `billing.invoice.manage`, and every export is audit-logged **before** the stream
    starts.

    **Complete in the sense §5.2 means it** — "enough to do the books without touching the database".
    The gateway fee is why this could not be built earlier: `Payment` had no fee column at all (#710),
    and an export that silently omits fees is worse than no export, because it does not fail, it just
    never ties out.

    One row per document and one row per money movement, each tagged with a `record_type` of `invoice`,
    `credit_note` or `payment`. A credit note is a **positive** amount under its own type, never a
    negative invoice — sign conventions differ between accounting packages, and a reader filtering on
    the type cannot get the direction wrong. A column that does not apply to a row is **empty, not
    zero**: `fee_minor` empty means the gateway never told us, which is a different fact from a fee of
    nothing.

    **Reproducible**: it reads issued, immutable documents over a closed range in a total order, so two
    runs return identical bytes. Amounts are integer minor units beside their ISO code, and
    `fee_currency` is separate because a gateway reports its cut in the currency the money **settles**
    in, not the one the customer was charged.

    ⛔ **Not the revenue summary** — that is `getRevenueSummary`, and it answers a different question:
    this file says what was invoiced and collected, that one says what was *earned*. Under the owner's
    2026-08-02 ruling a term paid up front is deferred and released monthly, so on a three-year domain
    term the two differ by most of the invoice. ⛔ Not the Xero / QuickBooks formats either: those need
    Zinn Digital® Ltd's chart of accounts, and inventing nominal codes would import cleanly into the
    wrong ledger accounts.

    Args:
        from_ (datetime.date):
        to (datetime.date):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | str]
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
) -> Error | str | None:
    """Download the period accounting CSV (staff).

     The file a bookkeeper does the period's books from (docs/34 §5.2): every invoice, credit note,
    payment and refund issued in the range, with the **gateway fees** and the FX rates that were used.
    Requires staff + `billing.invoice.manage`, and every export is audit-logged **before** the stream
    starts.

    **Complete in the sense §5.2 means it** — "enough to do the books without touching the database".
    The gateway fee is why this could not be built earlier: `Payment` had no fee column at all (#710),
    and an export that silently omits fees is worse than no export, because it does not fail, it just
    never ties out.

    One row per document and one row per money movement, each tagged with a `record_type` of `invoice`,
    `credit_note` or `payment`. A credit note is a **positive** amount under its own type, never a
    negative invoice — sign conventions differ between accounting packages, and a reader filtering on
    the type cannot get the direction wrong. A column that does not apply to a row is **empty, not
    zero**: `fee_minor` empty means the gateway never told us, which is a different fact from a fee of
    nothing.

    **Reproducible**: it reads issued, immutable documents over a closed range in a total order, so two
    runs return identical bytes. Amounts are integer minor units beside their ISO code, and
    `fee_currency` is separate because a gateway reports its cut in the currency the money **settles**
    in, not the one the customer was charged.

    ⛔ **Not the revenue summary** — that is `getRevenueSummary`, and it answers a different question:
    this file says what was invoiced and collected, that one says what was *earned*. Under the owner's
    2026-08-02 ruling a term paid up front is deferred and released monthly, so on a three-year domain
    term the two differ by most of the invoice. ⛔ Not the Xero / QuickBooks formats either: those need
    Zinn Digital® Ltd's chart of accounts, and inventing nominal codes would import cleanly into the
    wrong ledger accounts.

    Args:
        from_ (datetime.date):
        to (datetime.date):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | str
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
) -> Response[Error | str]:
    """Download the period accounting CSV (staff).

     The file a bookkeeper does the period's books from (docs/34 §5.2): every invoice, credit note,
    payment and refund issued in the range, with the **gateway fees** and the FX rates that were used.
    Requires staff + `billing.invoice.manage`, and every export is audit-logged **before** the stream
    starts.

    **Complete in the sense §5.2 means it** — "enough to do the books without touching the database".
    The gateway fee is why this could not be built earlier: `Payment` had no fee column at all (#710),
    and an export that silently omits fees is worse than no export, because it does not fail, it just
    never ties out.

    One row per document and one row per money movement, each tagged with a `record_type` of `invoice`,
    `credit_note` or `payment`. A credit note is a **positive** amount under its own type, never a
    negative invoice — sign conventions differ between accounting packages, and a reader filtering on
    the type cannot get the direction wrong. A column that does not apply to a row is **empty, not
    zero**: `fee_minor` empty means the gateway never told us, which is a different fact from a fee of
    nothing.

    **Reproducible**: it reads issued, immutable documents over a closed range in a total order, so two
    runs return identical bytes. Amounts are integer minor units beside their ISO code, and
    `fee_currency` is separate because a gateway reports its cut in the currency the money **settles**
    in, not the one the customer was charged.

    ⛔ **Not the revenue summary** — that is `getRevenueSummary`, and it answers a different question:
    this file says what was invoiced and collected, that one says what was *earned*. Under the owner's
    2026-08-02 ruling a term paid up front is deferred and released monthly, so on a three-year domain
    term the two differ by most of the invoice. ⛔ Not the Xero / QuickBooks formats either: those need
    Zinn Digital® Ltd's chart of accounts, and inventing nominal codes would import cleanly into the
    wrong ledger accounts.

    Args:
        from_ (datetime.date):
        to (datetime.date):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | str]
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
) -> Error | str | None:
    """Download the period accounting CSV (staff).

     The file a bookkeeper does the period's books from (docs/34 §5.2): every invoice, credit note,
    payment and refund issued in the range, with the **gateway fees** and the FX rates that were used.
    Requires staff + `billing.invoice.manage`, and every export is audit-logged **before** the stream
    starts.

    **Complete in the sense §5.2 means it** — "enough to do the books without touching the database".
    The gateway fee is why this could not be built earlier: `Payment` had no fee column at all (#710),
    and an export that silently omits fees is worse than no export, because it does not fail, it just
    never ties out.

    One row per document and one row per money movement, each tagged with a `record_type` of `invoice`,
    `credit_note` or `payment`. A credit note is a **positive** amount under its own type, never a
    negative invoice — sign conventions differ between accounting packages, and a reader filtering on
    the type cannot get the direction wrong. A column that does not apply to a row is **empty, not
    zero**: `fee_minor` empty means the gateway never told us, which is a different fact from a fee of
    nothing.

    **Reproducible**: it reads issued, immutable documents over a closed range in a total order, so two
    runs return identical bytes. Amounts are integer minor units beside their ISO code, and
    `fee_currency` is separate because a gateway reports its cut in the currency the money **settles**
    in, not the one the customer was charged.

    ⛔ **Not the revenue summary** — that is `getRevenueSummary`, and it answers a different question:
    this file says what was invoiced and collected, that one says what was *earned*. Under the owner's
    2026-08-02 ruling a term paid up front is deferred and released monthly, so on a three-year domain
    term the two differ by most of the invoice. ⛔ Not the Xero / QuickBooks formats either: those need
    Zinn Digital® Ltd's chart of accounts, and inventing nominal codes would import cleanly into the
    wrong ledger accounts.

    Args:
        from_ (datetime.date):
        to (datetime.date):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | str
    """

    return (
        await asyncio_detailed(
            client=client,
            from_=from_,
            to=to,
        )
    ).parsed
