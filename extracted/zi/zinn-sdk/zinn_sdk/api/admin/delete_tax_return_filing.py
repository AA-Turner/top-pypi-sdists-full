from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.tax_return_filing_delete import TaxReturnFilingDelete
from ...types import Response


def _get_kwargs(
    filing_id: UUID,
    *,
    body: TaxReturnFilingDelete,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "delete",
        "url": "/v1/admin/accounting/tax/returns/filings/{filing_id}".format(
            filing_id=quote(str(filing_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Any | Error | None:
    if response.status_code == 204:
        response_204 = cast(Any, None)
        return response_204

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Any | Error]:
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
    body: TaxReturnFilingDelete,
) -> Response[Any | Error]:
    """Delete a filing record that records no real submission (staff).

     For a test row or a duplicate. A `reason` is required; the audit row
    `accounting.tax_return_filing_deleted` keeps the whole row in `before` and is written in the same
    transaction. Deleting the filing that stopped a period's reminders re-arms them, which is correct:
    nothing real stands behind it.

    Args:
        filing_id (UUID):
        body (TaxReturnFilingDelete):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error]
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
    body: TaxReturnFilingDelete,
) -> Any | Error | None:
    """Delete a filing record that records no real submission (staff).

     For a test row or a duplicate. A `reason` is required; the audit row
    `accounting.tax_return_filing_deleted` keeps the whole row in `before` and is written in the same
    transaction. Deleting the filing that stopped a period's reminders re-arms them, which is correct:
    nothing real stands behind it.

    Args:
        filing_id (UUID):
        body (TaxReturnFilingDelete):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error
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
    body: TaxReturnFilingDelete,
) -> Response[Any | Error]:
    """Delete a filing record that records no real submission (staff).

     For a test row or a duplicate. A `reason` is required; the audit row
    `accounting.tax_return_filing_deleted` keeps the whole row in `before` and is written in the same
    transaction. Deleting the filing that stopped a period's reminders re-arms them, which is correct:
    nothing real stands behind it.

    Args:
        filing_id (UUID):
        body (TaxReturnFilingDelete):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error]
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
    body: TaxReturnFilingDelete,
) -> Any | Error | None:
    """Delete a filing record that records no real submission (staff).

     For a test row or a duplicate. A `reason` is required; the audit row
    `accounting.tax_return_filing_deleted` keeps the whole row in `before` and is written in the same
    transaction. Deleting the filing that stopped a period's reminders re-arms them, which is correct:
    nothing real stands behind it.

    Args:
        filing_id (UUID):
        body (TaxReturnFilingDelete):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error
    """

    return (
        await asyncio_detailed(
            filing_id=filing_id,
            client=client,
            body=body,
        )
    ).parsed
