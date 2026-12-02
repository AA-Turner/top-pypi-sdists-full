import datetime
from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.get_tax_return_return_type import GetTaxReturnReturnType
from ...models.tax_return_figures import TaxReturnFigures
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    return_type: GetTaxReturnReturnType | Unset = GetTaxReturnReturnType.NON_UNION_OSS,
    from_: datetime.date | Unset = UNSET,
    to: datetime.date | Unset = UNSET,
    year: int | Unset = UNSET,
    quarter: int | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_return_type: str | Unset = UNSET
    if not isinstance(return_type, Unset):
        json_return_type = return_type.value

    params["return_type"] = json_return_type

    json_from_: str | Unset = UNSET
    if not isinstance(from_, Unset):
        json_from_ = from_.isoformat()
    params["from"] = json_from_

    json_to: str | Unset = UNSET
    if not isinstance(to, Unset):
        json_to = to.isoformat()
    params["to"] = json_to

    params["year"] = year

    params["quarter"] = quarter

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/accounting/tax/returns",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | TaxReturnFigures | None:
    if response.status_code == 200:
        response_200 = TaxReturnFigures.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | TaxReturnFigures]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    return_type: GetTaxReturnReturnType | Unset = GetTaxReturnReturnType.NON_UNION_OSS,
    from_: datetime.date | Unset = UNSET,
    to: datetime.date | Unset = UNSET,
    year: int | Unset = UNSET,
    quarter: int | Unset = UNSET,
) -> Response[Error | TaxReturnFigures]:
    """The VAT return figures for a period, per member state and rate band (staff).

     `docs/34` §5, #1483. The screen the owner files from — he is his own accountant and types these
    numbers into Irish Revenue's non-Union OSS portal himself.

    A **`GROUP BY` over captured lines**, never a re-derivation: `tax_return`, `place_of_supply` and
    `tax_rate_bps` are frozen onto each invoice line at issue, so a past quarter cannot quietly restate
    itself when the rate table changes.

    ⛔ **Credit notes are subtracted**, per band. A return that only added would over-declare, and over-
    declared VAT is money paid to a tax authority that was already refunded to the customer. A band can
    therefore legitimately be **negative**.

    ⛔ **A nil return is still required** — three consecutive missed returns is exclusion from the scheme
    plus a two-year quarantine — so an empty period answers `is_nil: true` rather than an empty list the
    caller might render as "nothing to do".

    Non-Union OSS is filed in **euro**, converted at the **ECB rate on the last day of the period**
    (Art. 366). `rate_date` is the date the ECB actually **published** those rates, which is the next
    publication day after `period_end` whenever the quarter ends on a weekend or a holiday — every 31
    December, and roughly half of all quarters (Art. 366(2), forward, never backward). A currency the
    ECB does not publish converts at the European Commission's InforEuro rate for the period-end month.
    Cite `rate_date`, never the period end.

    Args:
        return_type (GetTaxReturnReturnType | Unset):  Default:
            GetTaxReturnReturnType.NON_UNION_OSS.
        from_ (datetime.date | Unset):
        to (datetime.date | Unset):
        year (int | Unset):
        quarter (int | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TaxReturnFigures]
    """

    kwargs = _get_kwargs(
        return_type=return_type,
        from_=from_,
        to=to,
        year=year,
        quarter=quarter,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    return_type: GetTaxReturnReturnType | Unset = GetTaxReturnReturnType.NON_UNION_OSS,
    from_: datetime.date | Unset = UNSET,
    to: datetime.date | Unset = UNSET,
    year: int | Unset = UNSET,
    quarter: int | Unset = UNSET,
) -> Error | TaxReturnFigures | None:
    """The VAT return figures for a period, per member state and rate band (staff).

     `docs/34` §5, #1483. The screen the owner files from — he is his own accountant and types these
    numbers into Irish Revenue's non-Union OSS portal himself.

    A **`GROUP BY` over captured lines**, never a re-derivation: `tax_return`, `place_of_supply` and
    `tax_rate_bps` are frozen onto each invoice line at issue, so a past quarter cannot quietly restate
    itself when the rate table changes.

    ⛔ **Credit notes are subtracted**, per band. A return that only added would over-declare, and over-
    declared VAT is money paid to a tax authority that was already refunded to the customer. A band can
    therefore legitimately be **negative**.

    ⛔ **A nil return is still required** — three consecutive missed returns is exclusion from the scheme
    plus a two-year quarantine — so an empty period answers `is_nil: true` rather than an empty list the
    caller might render as "nothing to do".

    Non-Union OSS is filed in **euro**, converted at the **ECB rate on the last day of the period**
    (Art. 366). `rate_date` is the date the ECB actually **published** those rates, which is the next
    publication day after `period_end` whenever the quarter ends on a weekend or a holiday — every 31
    December, and roughly half of all quarters (Art. 366(2), forward, never backward). A currency the
    ECB does not publish converts at the European Commission's InforEuro rate for the period-end month.
    Cite `rate_date`, never the period end.

    Args:
        return_type (GetTaxReturnReturnType | Unset):  Default:
            GetTaxReturnReturnType.NON_UNION_OSS.
        from_ (datetime.date | Unset):
        to (datetime.date | Unset):
        year (int | Unset):
        quarter (int | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TaxReturnFigures
    """

    return sync_detailed(
        client=client,
        return_type=return_type,
        from_=from_,
        to=to,
        year=year,
        quarter=quarter,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    return_type: GetTaxReturnReturnType | Unset = GetTaxReturnReturnType.NON_UNION_OSS,
    from_: datetime.date | Unset = UNSET,
    to: datetime.date | Unset = UNSET,
    year: int | Unset = UNSET,
    quarter: int | Unset = UNSET,
) -> Response[Error | TaxReturnFigures]:
    """The VAT return figures for a period, per member state and rate band (staff).

     `docs/34` §5, #1483. The screen the owner files from — he is his own accountant and types these
    numbers into Irish Revenue's non-Union OSS portal himself.

    A **`GROUP BY` over captured lines**, never a re-derivation: `tax_return`, `place_of_supply` and
    `tax_rate_bps` are frozen onto each invoice line at issue, so a past quarter cannot quietly restate
    itself when the rate table changes.

    ⛔ **Credit notes are subtracted**, per band. A return that only added would over-declare, and over-
    declared VAT is money paid to a tax authority that was already refunded to the customer. A band can
    therefore legitimately be **negative**.

    ⛔ **A nil return is still required** — three consecutive missed returns is exclusion from the scheme
    plus a two-year quarantine — so an empty period answers `is_nil: true` rather than an empty list the
    caller might render as "nothing to do".

    Non-Union OSS is filed in **euro**, converted at the **ECB rate on the last day of the period**
    (Art. 366). `rate_date` is the date the ECB actually **published** those rates, which is the next
    publication day after `period_end` whenever the quarter ends on a weekend or a holiday — every 31
    December, and roughly half of all quarters (Art. 366(2), forward, never backward). A currency the
    ECB does not publish converts at the European Commission's InforEuro rate for the period-end month.
    Cite `rate_date`, never the period end.

    Args:
        return_type (GetTaxReturnReturnType | Unset):  Default:
            GetTaxReturnReturnType.NON_UNION_OSS.
        from_ (datetime.date | Unset):
        to (datetime.date | Unset):
        year (int | Unset):
        quarter (int | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TaxReturnFigures]
    """

    kwargs = _get_kwargs(
        return_type=return_type,
        from_=from_,
        to=to,
        year=year,
        quarter=quarter,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    return_type: GetTaxReturnReturnType | Unset = GetTaxReturnReturnType.NON_UNION_OSS,
    from_: datetime.date | Unset = UNSET,
    to: datetime.date | Unset = UNSET,
    year: int | Unset = UNSET,
    quarter: int | Unset = UNSET,
) -> Error | TaxReturnFigures | None:
    """The VAT return figures for a period, per member state and rate band (staff).

     `docs/34` §5, #1483. The screen the owner files from — he is his own accountant and types these
    numbers into Irish Revenue's non-Union OSS portal himself.

    A **`GROUP BY` over captured lines**, never a re-derivation: `tax_return`, `place_of_supply` and
    `tax_rate_bps` are frozen onto each invoice line at issue, so a past quarter cannot quietly restate
    itself when the rate table changes.

    ⛔ **Credit notes are subtracted**, per band. A return that only added would over-declare, and over-
    declared VAT is money paid to a tax authority that was already refunded to the customer. A band can
    therefore legitimately be **negative**.

    ⛔ **A nil return is still required** — three consecutive missed returns is exclusion from the scheme
    plus a two-year quarantine — so an empty period answers `is_nil: true` rather than an empty list the
    caller might render as "nothing to do".

    Non-Union OSS is filed in **euro**, converted at the **ECB rate on the last day of the period**
    (Art. 366). `rate_date` is the date the ECB actually **published** those rates, which is the next
    publication day after `period_end` whenever the quarter ends on a weekend or a holiday — every 31
    December, and roughly half of all quarters (Art. 366(2), forward, never backward). A currency the
    ECB does not publish converts at the European Commission's InforEuro rate for the period-end month.
    Cite `rate_date`, never the period end.

    Args:
        return_type (GetTaxReturnReturnType | Unset):  Default:
            GetTaxReturnReturnType.NON_UNION_OSS.
        from_ (datetime.date | Unset):
        to (datetime.date | Unset):
        year (int | Unset):
        quarter (int | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TaxReturnFigures
    """

    return (
        await asyncio_detailed(
            client=client,
            return_type=return_type,
            from_=from_,
            to=to,
            year=year,
            quarter=quarter,
        )
    ).parsed
