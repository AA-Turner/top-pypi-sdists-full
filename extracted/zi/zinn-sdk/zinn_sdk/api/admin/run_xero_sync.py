from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.xero_sync_run_request import XeroSyncRunRequest
from ...models.xero_sync_run_result import XeroSyncRunResult
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: XeroSyncRunRequest | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/accounting/xero/sync",
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | XeroSyncRunResult | None:
    if response.status_code == 200:
        response_200 = XeroSyncRunResult.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 422:
        response_422 = XeroSyncRunResult.from_dict(response.json())

        return response_422

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | XeroSyncRunResult]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: XeroSyncRunRequest | Unset = UNSET,
) -> Response[Error | XeroSyncRunResult]:
    """Post a period's sales and VAT to Xero (staff).

     docs/311. Posts one summary sales invoice per `(period, settlement rail, currency)`, lines split by
    VAT treatment, each carrying the Xero tax rate that treatment maps to.

    ⛔⛔ **It never posts money.** Stripe, PayPal and the bank feeds already bring cash into Xero; re-
    importing it double-counts it. The access token this engine holds does not carry
    `accounting.banktransactions` or `accounting.payments`, so Xero itself refuses — the rule is a
    property of the credential, not a code path.

    ⛔ **Idempotent.** Every document carries a deterministic `ZD-` reference and is searched for before
    it is created, so a re-run never produces a second invoice. An already-AUTHORISED document is never
    mutated; if its figures no longer match, the run reports the delta and **fails** rather than
    restating a filed period.

    `finalise` moves the period's documents from DRAFT to AUTHORISED. The weekly schedule passes `false`
    for the open month and `true` for the closed one.

    Args:
        body (XeroSyncRunRequest | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | XeroSyncRunResult]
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
    body: XeroSyncRunRequest | Unset = UNSET,
) -> Error | XeroSyncRunResult | None:
    """Post a period's sales and VAT to Xero (staff).

     docs/311. Posts one summary sales invoice per `(period, settlement rail, currency)`, lines split by
    VAT treatment, each carrying the Xero tax rate that treatment maps to.

    ⛔⛔ **It never posts money.** Stripe, PayPal and the bank feeds already bring cash into Xero; re-
    importing it double-counts it. The access token this engine holds does not carry
    `accounting.banktransactions` or `accounting.payments`, so Xero itself refuses — the rule is a
    property of the credential, not a code path.

    ⛔ **Idempotent.** Every document carries a deterministic `ZD-` reference and is searched for before
    it is created, so a re-run never produces a second invoice. An already-AUTHORISED document is never
    mutated; if its figures no longer match, the run reports the delta and **fails** rather than
    restating a filed period.

    `finalise` moves the period's documents from DRAFT to AUTHORISED. The weekly schedule passes `false`
    for the open month and `true` for the closed one.

    Args:
        body (XeroSyncRunRequest | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | XeroSyncRunResult
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: XeroSyncRunRequest | Unset = UNSET,
) -> Response[Error | XeroSyncRunResult]:
    """Post a period's sales and VAT to Xero (staff).

     docs/311. Posts one summary sales invoice per `(period, settlement rail, currency)`, lines split by
    VAT treatment, each carrying the Xero tax rate that treatment maps to.

    ⛔⛔ **It never posts money.** Stripe, PayPal and the bank feeds already bring cash into Xero; re-
    importing it double-counts it. The access token this engine holds does not carry
    `accounting.banktransactions` or `accounting.payments`, so Xero itself refuses — the rule is a
    property of the credential, not a code path.

    ⛔ **Idempotent.** Every document carries a deterministic `ZD-` reference and is searched for before
    it is created, so a re-run never produces a second invoice. An already-AUTHORISED document is never
    mutated; if its figures no longer match, the run reports the delta and **fails** rather than
    restating a filed period.

    `finalise` moves the period's documents from DRAFT to AUTHORISED. The weekly schedule passes `false`
    for the open month and `true` for the closed one.

    Args:
        body (XeroSyncRunRequest | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | XeroSyncRunResult]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: XeroSyncRunRequest | Unset = UNSET,
) -> Error | XeroSyncRunResult | None:
    """Post a period's sales and VAT to Xero (staff).

     docs/311. Posts one summary sales invoice per `(period, settlement rail, currency)`, lines split by
    VAT treatment, each carrying the Xero tax rate that treatment maps to.

    ⛔⛔ **It never posts money.** Stripe, PayPal and the bank feeds already bring cash into Xero; re-
    importing it double-counts it. The access token this engine holds does not carry
    `accounting.banktransactions` or `accounting.payments`, so Xero itself refuses — the rule is a
    property of the credential, not a code path.

    ⛔ **Idempotent.** Every document carries a deterministic `ZD-` reference and is searched for before
    it is created, so a re-run never produces a second invoice. An already-AUTHORISED document is never
    mutated; if its figures no longer match, the run reports the delta and **fails** rather than
    restating a filed period.

    `finalise` moves the period's documents from DRAFT to AUTHORISED. The weekly schedule passes `false`
    for the open month and `true` for the closed one.

    Args:
        body (XeroSyncRunRequest | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | XeroSyncRunResult
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
