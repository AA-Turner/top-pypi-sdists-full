from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.tax_service_class_row import TaxServiceClassRow
from ...models.tax_service_class_set import TaxServiceClassSet
from ...types import Response


def _get_kwargs(
    *,
    body: TaxServiceClassSet,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/admin/accounting/tax/service-classes",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | TaxServiceClassRow | None:
    if response.status_code == 200:
        response_200 = TaxServiceClassRow.from_dict(response.json())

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
) -> Response[Error | TaxServiceClassRow]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: TaxServiceClassSet,
) -> Response[Error | TaxServiceClassRow]:
    """Classify one sellable thing for VAT (staff).

     `PUT` because `(subject_type, subject_key)` is the identity and there is exactly one answer per
    sellable thing — re-sending the same body is a no-op, which is what a double click on a select
    produces.

    Editing this **never moves an invoice already issued**: the resolved classification is frozen onto
    the order line and copied to the invoice line at issue (`docs/34` §1.4), so a correction applies to
    future sales only.

    Args:
        body (TaxServiceClassSet):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TaxServiceClassRow]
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
    body: TaxServiceClassSet,
) -> Error | TaxServiceClassRow | None:
    """Classify one sellable thing for VAT (staff).

     `PUT` because `(subject_type, subject_key)` is the identity and there is exactly one answer per
    sellable thing — re-sending the same body is a no-op, which is what a double click on a select
    produces.

    Editing this **never moves an invoice already issued**: the resolved classification is frozen onto
    the order line and copied to the invoice line at issue (`docs/34` §1.4), so a correction applies to
    future sales only.

    Args:
        body (TaxServiceClassSet):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TaxServiceClassRow
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: TaxServiceClassSet,
) -> Response[Error | TaxServiceClassRow]:
    """Classify one sellable thing for VAT (staff).

     `PUT` because `(subject_type, subject_key)` is the identity and there is exactly one answer per
    sellable thing — re-sending the same body is a no-op, which is what a double click on a select
    produces.

    Editing this **never moves an invoice already issued**: the resolved classification is frozen onto
    the order line and copied to the invoice line at issue (`docs/34` §1.4), so a correction applies to
    future sales only.

    Args:
        body (TaxServiceClassSet):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TaxServiceClassRow]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: TaxServiceClassSet,
) -> Error | TaxServiceClassRow | None:
    """Classify one sellable thing for VAT (staff).

     `PUT` because `(subject_type, subject_key)` is the identity and there is exactly one answer per
    sellable thing — re-sending the same body is a no-op, which is what a double click on a select
    produces.

    Editing this **never moves an invoice already issued**: the resolved classification is frozen onto
    the order line and copied to the invoice line at issue (`docs/34` §1.4), so a correction applies to
    future sales only.

    Args:
        body (TaxServiceClassSet):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TaxServiceClassRow
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
