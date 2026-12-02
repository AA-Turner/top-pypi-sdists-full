from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_tax_return_filings_return_type import ListTaxReturnFilingsReturnType
from ...models.tax_return_filing_list import TaxReturnFilingList
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    return_type: ListTaxReturnFilingsReturnType | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_return_type: str | Unset = UNSET
    if not isinstance(return_type, Unset):
        json_return_type = return_type.value

    params["return_type"] = json_return_type

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/accounting/tax/returns/filings",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | TaxReturnFilingList | None:
    if response.status_code == 200:
        response_200 = TaxReturnFilingList.from_dict(response.json())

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
) -> Response[Error | TaxReturnFilingList]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    return_type: ListTaxReturnFilingsReturnType | Unset = UNSET,
) -> Response[Error | TaxReturnFilingList]:
    """What was actually filed with a tax authority, and when (staff).

    Args:
        return_type (ListTaxReturnFilingsReturnType | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TaxReturnFilingList]
    """

    kwargs = _get_kwargs(
        return_type=return_type,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    return_type: ListTaxReturnFilingsReturnType | Unset = UNSET,
) -> Error | TaxReturnFilingList | None:
    """What was actually filed with a tax authority, and when (staff).

    Args:
        return_type (ListTaxReturnFilingsReturnType | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TaxReturnFilingList
    """

    return sync_detailed(
        client=client,
        return_type=return_type,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    return_type: ListTaxReturnFilingsReturnType | Unset = UNSET,
) -> Response[Error | TaxReturnFilingList]:
    """What was actually filed with a tax authority, and when (staff).

    Args:
        return_type (ListTaxReturnFilingsReturnType | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TaxReturnFilingList]
    """

    kwargs = _get_kwargs(
        return_type=return_type,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    return_type: ListTaxReturnFilingsReturnType | Unset = UNSET,
) -> Error | TaxReturnFilingList | None:
    """What was actually filed with a tax authority, and when (staff).

    Args:
        return_type (ListTaxReturnFilingsReturnType | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TaxReturnFilingList
    """

    return (
        await asyncio_detailed(
            client=client,
            return_type=return_type,
        )
    ).parsed
