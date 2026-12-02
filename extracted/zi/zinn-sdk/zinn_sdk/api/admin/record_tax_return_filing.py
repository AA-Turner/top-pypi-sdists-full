from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.tax_return_filing import TaxReturnFiling
from ...models.tax_return_filing_create import TaxReturnFilingCreate
from ...types import Response


def _get_kwargs(
    *,
    body: TaxReturnFilingCreate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/accounting/tax/returns/filings",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | TaxReturnFiling | None:
    if response.status_code == 201:
        response_201 = TaxReturnFiling.from_dict(response.json())

        return response_201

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
) -> Response[Error | TaxReturnFiling]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: TaxReturnFilingCreate,
) -> Response[Error | TaxReturnFiling]:
    """Record that a period's return was submitted (staff).

     Freezes the figures that were submitted, so a later credit note against the period shows as a
    **divergence to declare on the next return** rather than silently restating history.

    ⛔ **`net_minor` and `vat_minor` are required and must match what the period computes to right now.**
    Between reading the screen and pressing the button the 2-minutely invoice sweep can issue into the
    period; without the check the platform would record a figure the operator never saw and never typed
    into the portal. A mismatch is a 422 naming both numbers.

    ⛔ **Write-once, and NOT unique per period.** A filing is evidence of an act that already happened,
    so it is never edited — but amending a submitted OSS return is a real and expected act, so a period
    may carry an original filing and later amendments. The newest `filed_at` for a period is what we
    filed; the rest is the amendment history.

    Args:
        body (TaxReturnFilingCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TaxReturnFiling]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: TaxReturnFilingCreate,
) -> Error | TaxReturnFiling | None:
    """Record that a period's return was submitted (staff).

     Freezes the figures that were submitted, so a later credit note against the period shows as a
    **divergence to declare on the next return** rather than silently restating history.

    ⛔ **`net_minor` and `vat_minor` are required and must match what the period computes to right now.**
    Between reading the screen and pressing the button the 2-minutely invoice sweep can issue into the
    period; without the check the platform would record a figure the operator never saw and never typed
    into the portal. A mismatch is a 422 naming both numbers.

    ⛔ **Write-once, and NOT unique per period.** A filing is evidence of an act that already happened,
    so it is never edited — but amending a submitted OSS return is a real and expected act, so a period
    may carry an original filing and later amendments. The newest `filed_at` for a period is what we
    filed; the rest is the amendment history.

    Args:
        body (TaxReturnFilingCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TaxReturnFiling
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: TaxReturnFilingCreate,
) -> Response[Error | TaxReturnFiling]:
    """Record that a period's return was submitted (staff).

     Freezes the figures that were submitted, so a later credit note against the period shows as a
    **divergence to declare on the next return** rather than silently restating history.

    ⛔ **`net_minor` and `vat_minor` are required and must match what the period computes to right now.**
    Between reading the screen and pressing the button the 2-minutely invoice sweep can issue into the
    period; without the check the platform would record a figure the operator never saw and never typed
    into the portal. A mismatch is a 422 naming both numbers.

    ⛔ **Write-once, and NOT unique per period.** A filing is evidence of an act that already happened,
    so it is never edited — but amending a submitted OSS return is a real and expected act, so a period
    may carry an original filing and later amendments. The newest `filed_at` for a period is what we
    filed; the rest is the amendment history.

    Args:
        body (TaxReturnFilingCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TaxReturnFiling]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: TaxReturnFilingCreate,
) -> Error | TaxReturnFiling | None:
    """Record that a period's return was submitted (staff).

     Freezes the figures that were submitted, so a later credit note against the period shows as a
    **divergence to declare on the next return** rather than silently restating history.

    ⛔ **`net_minor` and `vat_minor` are required and must match what the period computes to right now.**
    Between reading the screen and pressing the button the 2-minutely invoice sweep can issue into the
    period; without the check the platform would record a figure the operator never saw and never typed
    into the portal. A mismatch is a 422 naming both numbers.

    ⛔ **Write-once, and NOT unique per period.** A filing is evidence of an act that already happened,
    so it is never edited — but amending a submitted OSS return is a real and expected act, so a period
    may carry an original filing and later amendments. The newest `filed_at` for a period is what we
    filed; the rest is the amendment history.

    Args:
        body (TaxReturnFilingCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TaxReturnFiling
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
