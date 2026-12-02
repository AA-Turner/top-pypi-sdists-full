from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.tax_return_filing import TaxReturnFiling
from ...models.tax_return_filing_correction import TaxReturnFilingCorrection
from ...types import Response


def _get_kwargs(
    filing_id: UUID,
    *,
    body: TaxReturnFilingCorrection,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/admin/accounting/tax/returns/filings/{filing_id}".format(
            filing_id=quote(str(filing_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | TaxReturnFiling | None:
    if response.status_code == 200:
        response_200 = TaxReturnFiling.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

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
    filing_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: TaxReturnFilingCorrection,
) -> Response[Error | TaxReturnFiling]:
    """Correct a filing record that is wrong about the act it records (staff).

     For a RECORD that is wrong about the one submission it records: a figure in the wrong box, a receipt
    number found later, a nil flag on a return that was not nil. ⛔ Not an amended return — that is a
    second act on the authority's portal and is a second filing (`POST` on the collection).
    `return_type`, the period and the currency cannot be corrected: a row about the wrong return is
    deleted and the right one recorded. A `reason` is required; the audit row
    `accounting.tax_return_filing_corrected` is written in the same transaction and carries `before` and
    `after` for every changed field. A non-blank `reference` can be replaced, never removed.

    Args:
        filing_id (UUID):
        body (TaxReturnFilingCorrection):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TaxReturnFiling]
    """

    kwargs = _get_kwargs(
        filing_id=filing_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    filing_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: TaxReturnFilingCorrection,
) -> Error | TaxReturnFiling | None:
    """Correct a filing record that is wrong about the act it records (staff).

     For a RECORD that is wrong about the one submission it records: a figure in the wrong box, a receipt
    number found later, a nil flag on a return that was not nil. ⛔ Not an amended return — that is a
    second act on the authority's portal and is a second filing (`POST` on the collection).
    `return_type`, the period and the currency cannot be corrected: a row about the wrong return is
    deleted and the right one recorded. A `reason` is required; the audit row
    `accounting.tax_return_filing_corrected` is written in the same transaction and carries `before` and
    `after` for every changed field. A non-blank `reference` can be replaced, never removed.

    Args:
        filing_id (UUID):
        body (TaxReturnFilingCorrection):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TaxReturnFiling
    """

    return sync_detailed(
        filing_id=filing_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    filing_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: TaxReturnFilingCorrection,
) -> Response[Error | TaxReturnFiling]:
    """Correct a filing record that is wrong about the act it records (staff).

     For a RECORD that is wrong about the one submission it records: a figure in the wrong box, a receipt
    number found later, a nil flag on a return that was not nil. ⛔ Not an amended return — that is a
    second act on the authority's portal and is a second filing (`POST` on the collection).
    `return_type`, the period and the currency cannot be corrected: a row about the wrong return is
    deleted and the right one recorded. A `reason` is required; the audit row
    `accounting.tax_return_filing_corrected` is written in the same transaction and carries `before` and
    `after` for every changed field. A non-blank `reference` can be replaced, never removed.

    Args:
        filing_id (UUID):
        body (TaxReturnFilingCorrection):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TaxReturnFiling]
    """

    kwargs = _get_kwargs(
        filing_id=filing_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    filing_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: TaxReturnFilingCorrection,
) -> Error | TaxReturnFiling | None:
    """Correct a filing record that is wrong about the act it records (staff).

     For a RECORD that is wrong about the one submission it records: a figure in the wrong box, a receipt
    number found later, a nil flag on a return that was not nil. ⛔ Not an amended return — that is a
    second act on the authority's portal and is a second filing (`POST` on the collection).
    `return_type`, the period and the currency cannot be corrected: a row about the wrong return is
    deleted and the right one recorded. A `reason` is required; the audit row
    `accounting.tax_return_filing_corrected` is written in the same transaction and carries `before` and
    `after` for every changed field. A non-blank `reference` can be replaced, never removed.

    Args:
        filing_id (UUID):
        body (TaxReturnFilingCorrection):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TaxReturnFiling
    """

    return (
        await asyncio_detailed(
            filing_id=filing_id,
            client=client,
            body=body,
        )
    ).parsed
