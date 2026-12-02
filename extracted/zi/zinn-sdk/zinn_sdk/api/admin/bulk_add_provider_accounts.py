from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.provider_account_bulk_create import ProviderAccountBulkCreate
from ...models.provider_account_bulk_result import ProviderAccountBulkResult
from ...types import Response


def _get_kwargs(
    *,
    body: ProviderAccountBulkCreate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/provider-accounts/bulk",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ProviderAccountBulkResult | None:
    if response.status_code == 200:
        response_200 = ProviderAccountBulkResult.from_dict(response.json())

        return response_200

    if response.status_code == 201:
        response_201 = ProviderAccountBulkResult.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ProviderAccountBulkResult]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ProviderAccountBulkCreate,
) -> Response[Error | ProviderAccountBulkResult]:
    """Add many accounts of one vendor in a single call (staff, audit-logged).

     The pool operation that actually scales: one shared header (scope, category, vendor, optional
    ceiling), then one entry per account carrying only what differs. Built for the Footprint-Free line,
    where the unit is **hundreds** of Cloudflare accounts and the single-account form is a twelve-field
    form per account.

    Entries are probed **concurrently** and stored **independently**, and the response carries a verdict
    per entry in submission order. A hundred-account paste whose 57th token is a typo creates the other
    ninety-nine and names 57 — all-or-nothing would hand the operator a bisection. Re-pasting a list
    reports the accounts already in the pool as `skipped`, not `failed`, so "97 skipped, 3 created"
    reads as the success it is.

    `validate_only: true` probes every entry and stores **nothing** — the dry run to take before pasting
    four hundred credentials. Bounded at 100 entries per call: each costs a live vendor round trip in a
    synchronous staff request. Requires staff + `platform.provider_accounts.manage`.

    Args:
        body (ProviderAccountBulkCreate): The shared header, once, plus the entries. Scope is a
            header field on purpose and not per entry: a paste that mixed platform and customer
            accounts would put a customer's credential in the platform pool on one mistyped line, and
            no response field would show it.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ProviderAccountBulkResult]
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
    body: ProviderAccountBulkCreate,
) -> Error | ProviderAccountBulkResult | None:
    """Add many accounts of one vendor in a single call (staff, audit-logged).

     The pool operation that actually scales: one shared header (scope, category, vendor, optional
    ceiling), then one entry per account carrying only what differs. Built for the Footprint-Free line,
    where the unit is **hundreds** of Cloudflare accounts and the single-account form is a twelve-field
    form per account.

    Entries are probed **concurrently** and stored **independently**, and the response carries a verdict
    per entry in submission order. A hundred-account paste whose 57th token is a typo creates the other
    ninety-nine and names 57 — all-or-nothing would hand the operator a bisection. Re-pasting a list
    reports the accounts already in the pool as `skipped`, not `failed`, so "97 skipped, 3 created"
    reads as the success it is.

    `validate_only: true` probes every entry and stores **nothing** — the dry run to take before pasting
    four hundred credentials. Bounded at 100 entries per call: each costs a live vendor round trip in a
    synchronous staff request. Requires staff + `platform.provider_accounts.manage`.

    Args:
        body (ProviderAccountBulkCreate): The shared header, once, plus the entries. Scope is a
            header field on purpose and not per entry: a paste that mixed platform and customer
            accounts would put a customer's credential in the platform pool on one mistyped line, and
            no response field would show it.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ProviderAccountBulkResult
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ProviderAccountBulkCreate,
) -> Response[Error | ProviderAccountBulkResult]:
    """Add many accounts of one vendor in a single call (staff, audit-logged).

     The pool operation that actually scales: one shared header (scope, category, vendor, optional
    ceiling), then one entry per account carrying only what differs. Built for the Footprint-Free line,
    where the unit is **hundreds** of Cloudflare accounts and the single-account form is a twelve-field
    form per account.

    Entries are probed **concurrently** and stored **independently**, and the response carries a verdict
    per entry in submission order. A hundred-account paste whose 57th token is a typo creates the other
    ninety-nine and names 57 — all-or-nothing would hand the operator a bisection. Re-pasting a list
    reports the accounts already in the pool as `skipped`, not `failed`, so "97 skipped, 3 created"
    reads as the success it is.

    `validate_only: true` probes every entry and stores **nothing** — the dry run to take before pasting
    four hundred credentials. Bounded at 100 entries per call: each costs a live vendor round trip in a
    synchronous staff request. Requires staff + `platform.provider_accounts.manage`.

    Args:
        body (ProviderAccountBulkCreate): The shared header, once, plus the entries. Scope is a
            header field on purpose and not per entry: a paste that mixed platform and customer
            accounts would put a customer's credential in the platform pool on one mistyped line, and
            no response field would show it.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ProviderAccountBulkResult]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: ProviderAccountBulkCreate,
) -> Error | ProviderAccountBulkResult | None:
    """Add many accounts of one vendor in a single call (staff, audit-logged).

     The pool operation that actually scales: one shared header (scope, category, vendor, optional
    ceiling), then one entry per account carrying only what differs. Built for the Footprint-Free line,
    where the unit is **hundreds** of Cloudflare accounts and the single-account form is a twelve-field
    form per account.

    Entries are probed **concurrently** and stored **independently**, and the response carries a verdict
    per entry in submission order. A hundred-account paste whose 57th token is a typo creates the other
    ninety-nine and names 57 — all-or-nothing would hand the operator a bisection. Re-pasting a list
    reports the accounts already in the pool as `skipped`, not `failed`, so "97 skipped, 3 created"
    reads as the success it is.

    `validate_only: true` probes every entry and stores **nothing** — the dry run to take before pasting
    four hundred credentials. Bounded at 100 entries per call: each costs a live vendor round trip in a
    synchronous staff request. Requires staff + `platform.provider_accounts.manage`.

    Args:
        body (ProviderAccountBulkCreate): The shared header, once, plus the entries. Scope is a
            header field on purpose and not per entry: a paste that mixed platform and customer
            accounts would put a customer's credential in the platform pool on one mistyped line, and
            no response field would show it.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ProviderAccountBulkResult
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
