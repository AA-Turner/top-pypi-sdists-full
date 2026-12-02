from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.tax_rate import TaxRate
from ...models.tax_rate_create import TaxRateCreate
from ...types import Response


def _get_kwargs(
    *,
    body: TaxRateCreate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/accounting/tax/rates",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | TaxRate | None:
    if response.status_code == 201:
        response_201 = TaxRate.from_dict(response.json())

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | TaxRate]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: TaxRateCreate,
) -> Response[Error | TaxRate]:
    """Add a dated VAT rate for a country (staff).

     Rates are **basis points** — 20% is `2000`. A value between 1 and 99 is refused: every real standard
    or reduced rate is at least 1%, so `20` is a percentage typed into a basis-points field, and it
    would be stored, displayed as "0.20%", and undercharge VAT by a factor of 100 until an audit found
    it.

    Overlapping the same country and category is refused for the same reason as a registration overlap.
    A rate change is effective-dated: end the old row the day before the new one starts.

    Args:
        body (TaxRateCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TaxRate]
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
    body: TaxRateCreate,
) -> Error | TaxRate | None:
    """Add a dated VAT rate for a country (staff).

     Rates are **basis points** — 20% is `2000`. A value between 1 and 99 is refused: every real standard
    or reduced rate is at least 1%, so `20` is a percentage typed into a basis-points field, and it
    would be stored, displayed as "0.20%", and undercharge VAT by a factor of 100 until an audit found
    it.

    Overlapping the same country and category is refused for the same reason as a registration overlap.
    A rate change is effective-dated: end the old row the day before the new one starts.

    Args:
        body (TaxRateCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TaxRate
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: TaxRateCreate,
) -> Response[Error | TaxRate]:
    """Add a dated VAT rate for a country (staff).

     Rates are **basis points** — 20% is `2000`. A value between 1 and 99 is refused: every real standard
    or reduced rate is at least 1%, so `20` is a percentage typed into a basis-points field, and it
    would be stored, displayed as "0.20%", and undercharge VAT by a factor of 100 until an audit found
    it.

    Overlapping the same country and category is refused for the same reason as a registration overlap.
    A rate change is effective-dated: end the old row the day before the new one starts.

    Args:
        body (TaxRateCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TaxRate]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: TaxRateCreate,
) -> Error | TaxRate | None:
    """Add a dated VAT rate for a country (staff).

     Rates are **basis points** — 20% is `2000`. A value between 1 and 99 is refused: every real standard
    or reduced rate is at least 1%, so `20` is a percentage typed into a basis-points field, and it
    would be stored, displayed as "0.20%", and undercharge VAT by a factor of 100 until an audit found
    it.

    Overlapping the same country and category is refused for the same reason as a registration overlap.
    A rate change is effective-dated: end the old row the day before the new one starts.

    Args:
        body (TaxRateCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TaxRate
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
