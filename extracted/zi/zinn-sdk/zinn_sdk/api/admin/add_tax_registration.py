from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.tax_registration import TaxRegistration
from ...models.tax_registration_create import TaxRegistrationCreate
from ...types import Response


def _get_kwargs(
    *,
    body: TaxRegistrationCreate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/accounting/tax/registrations",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | TaxRegistration | None:
    if response.status_code == 201:
        response_201 = TaxRegistration.from_dict(response.json())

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
) -> Response[Error | TaxRegistration]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: TaxRegistrationCreate,
) -> Response[Error | TaxRegistration]:
    """Register the company for VAT in a jurisdiction (staff).

     ⛔ **This is the act that switches VAT on.** Refused if it would overlap an existing registration for
    the same jurisdiction: two rows in force at once makes the rate charged to a customer depend on row
    order rather than on a decision. Replace a registration by ending the old row first.

    An OSS scheme is filed under jurisdiction `EU`, never under a member state — it is one registration
    covering all of them, and a country-scoped OSS row would read as a local registration and put the
    money on the wrong return.

    Args:
        body (TaxRegistrationCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TaxRegistration]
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
    body: TaxRegistrationCreate,
) -> Error | TaxRegistration | None:
    """Register the company for VAT in a jurisdiction (staff).

     ⛔ **This is the act that switches VAT on.** Refused if it would overlap an existing registration for
    the same jurisdiction: two rows in force at once makes the rate charged to a customer depend on row
    order rather than on a decision. Replace a registration by ending the old row first.

    An OSS scheme is filed under jurisdiction `EU`, never under a member state — it is one registration
    covering all of them, and a country-scoped OSS row would read as a local registration and put the
    money on the wrong return.

    Args:
        body (TaxRegistrationCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TaxRegistration
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: TaxRegistrationCreate,
) -> Response[Error | TaxRegistration]:
    """Register the company for VAT in a jurisdiction (staff).

     ⛔ **This is the act that switches VAT on.** Refused if it would overlap an existing registration for
    the same jurisdiction: two rows in force at once makes the rate charged to a customer depend on row
    order rather than on a decision. Replace a registration by ending the old row first.

    An OSS scheme is filed under jurisdiction `EU`, never under a member state — it is one registration
    covering all of them, and a country-scoped OSS row would read as a local registration and put the
    money on the wrong return.

    Args:
        body (TaxRegistrationCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TaxRegistration]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: TaxRegistrationCreate,
) -> Error | TaxRegistration | None:
    """Register the company for VAT in a jurisdiction (staff).

     ⛔ **This is the act that switches VAT on.** Refused if it would overlap an existing registration for
    the same jurisdiction: two rows in force at once makes the rate charged to a customer depend on row
    order rather than on a decision. Replace a registration by ending the old row first.

    An OSS scheme is filed under jurisdiction `EU`, never under a member state — it is one registration
    covering all of them, and a country-scoped OSS row would read as a local registration and put the
    money on the wrong return.

    Args:
        body (TaxRegistrationCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TaxRegistration
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
