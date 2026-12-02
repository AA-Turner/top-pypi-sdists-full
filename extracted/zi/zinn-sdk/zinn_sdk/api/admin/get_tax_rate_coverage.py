from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.tax_rate_coverage import TaxRateCoverage
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/accounting/tax/coverage",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | TaxRateCoverage | None:
    if response.status_code == 200:
        response_200 = TaxRateCoverage.from_dict(response.json())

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
) -> Response[Error | TaxRateCoverage]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | TaxRateCoverage]:
    """Which jurisdictions have a VAT rate today, and which do not (staff).

     ⛔ **The gap this reports is silent everywhere else.** Rate lookup answers `0` when no row is in
    force, so once an OSS registration exists a member state with no rate row is charged **0% VAT** on
    every sale — no log, no alert, no failing test, and an invoice that looks perfectly normal.
    `CLAUDE.md` §2.40: a control only sees where it is pointed, so this is pointed at the member states
    that are *missing*.

    The seller's own jurisdiction is always reported. The other 26 member states are included only once
    an `EU` registration is in force — with no OSS registration there is nothing for them to be missing
    from.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TaxRateCoverage]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | TaxRateCoverage | None:
    """Which jurisdictions have a VAT rate today, and which do not (staff).

     ⛔ **The gap this reports is silent everywhere else.** Rate lookup answers `0` when no row is in
    force, so once an OSS registration exists a member state with no rate row is charged **0% VAT** on
    every sale — no log, no alert, no failing test, and an invoice that looks perfectly normal.
    `CLAUDE.md` §2.40: a control only sees where it is pointed, so this is pointed at the member states
    that are *missing*.

    The seller's own jurisdiction is always reported. The other 26 member states are included only once
    an `EU` registration is in force — with no OSS registration there is nothing for them to be missing
    from.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TaxRateCoverage
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | TaxRateCoverage]:
    """Which jurisdictions have a VAT rate today, and which do not (staff).

     ⛔ **The gap this reports is silent everywhere else.** Rate lookup answers `0` when no row is in
    force, so once an OSS registration exists a member state with no rate row is charged **0% VAT** on
    every sale — no log, no alert, no failing test, and an invoice that looks perfectly normal.
    `CLAUDE.md` §2.40: a control only sees where it is pointed, so this is pointed at the member states
    that are *missing*.

    The seller's own jurisdiction is always reported. The other 26 member states are included only once
    an `EU` registration is in force — with no OSS registration there is nothing for them to be missing
    from.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TaxRateCoverage]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | TaxRateCoverage | None:
    """Which jurisdictions have a VAT rate today, and which do not (staff).

     ⛔ **The gap this reports is silent everywhere else.** Rate lookup answers `0` when no row is in
    force, so once an OSS registration exists a member state with no rate row is charged **0% VAT** on
    every sale — no log, no alert, no failing test, and an invoice that looks perfectly normal.
    `CLAUDE.md` §2.40: a control only sees where it is pointed, so this is pointed at the member states
    that are *missing*.

    The seller's own jurisdiction is always reported. The other 26 member states are included only once
    an `EU` registration is in force — with no OSS registration there is nothing for them to be missing
    from.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TaxRateCoverage
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
