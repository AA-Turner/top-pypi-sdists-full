from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.billing_profile import BillingProfile
from ...models.billing_profile_update import BillingProfileUpdate
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: BillingProfileUpdate,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/billing/profile",
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> BillingProfile | Error | None:
    if response.status_code == 200:
        response_200 = BillingProfile.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[BillingProfile | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: BillingProfileUpdate,
    org_id: UUID | Unset = UNSET,
) -> Response[BillingProfile | Error]:
    """Replace the organization's billing profile.

     A full replace (PUT) of the editable "Bill to" fields; an omitted field resets to blank.
    `billing_address` (with its required `country`, needed for tax) is the one mandatory member. Editing
    changes only invoices issued **afterwards** — a past invoice snapshotted the buyer block at issue
    time and is never rewritten (docs/34 §1.1). `vat_status` is engine-owned (the validate-not-trust
    flow, §2.3) and is not accepted here. A changed `vat_number` (or a changed billing country with a
    number on file) is checked against the VAT registry **in this request**, bounded to three seconds,
    and the response carries the result: `valid` (VAT is removed on the next invoice where the reverse
    charge applies), `invalid`, or `pending` when the registry did not answer (VAT is charged and the
    number is re-checked daily). A number the registry cannot be asked about (for example a UK number)
    stays `unvalidated`. The save is never refused because a lookup failed. A `vat_number` whose country
    prefix names a different country from `billing_address.country` is refused with `422` (`XI` is
    accepted for `GB`, `EL` for `GR`). Requires `billing.invoice.manage` in the target organization.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (BillingProfileUpdate): Full replace of the editable billing-profile fields (PUT).
            Omitted fields reset to blank. `billing_address` is required (with its required
            `country`); `vat_status` and `updated_at` are not accepted (engine-owned / server-set).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BillingProfile | Error]
    """

    kwargs = _get_kwargs(
        body=body,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: BillingProfileUpdate,
    org_id: UUID | Unset = UNSET,
) -> BillingProfile | Error | None:
    """Replace the organization's billing profile.

     A full replace (PUT) of the editable "Bill to" fields; an omitted field resets to blank.
    `billing_address` (with its required `country`, needed for tax) is the one mandatory member. Editing
    changes only invoices issued **afterwards** — a past invoice snapshotted the buyer block at issue
    time and is never rewritten (docs/34 §1.1). `vat_status` is engine-owned (the validate-not-trust
    flow, §2.3) and is not accepted here. A changed `vat_number` (or a changed billing country with a
    number on file) is checked against the VAT registry **in this request**, bounded to three seconds,
    and the response carries the result: `valid` (VAT is removed on the next invoice where the reverse
    charge applies), `invalid`, or `pending` when the registry did not answer (VAT is charged and the
    number is re-checked daily). A number the registry cannot be asked about (for example a UK number)
    stays `unvalidated`. The save is never refused because a lookup failed. A `vat_number` whose country
    prefix names a different country from `billing_address.country` is refused with `422` (`XI` is
    accepted for `GB`, `EL` for `GR`). Requires `billing.invoice.manage` in the target organization.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (BillingProfileUpdate): Full replace of the editable billing-profile fields (PUT).
            Omitted fields reset to blank. `billing_address` is required (with its required
            `country`); `vat_status` and `updated_at` are not accepted (engine-owned / server-set).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BillingProfile | Error
    """

    return sync_detailed(
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: BillingProfileUpdate,
    org_id: UUID | Unset = UNSET,
) -> Response[BillingProfile | Error]:
    """Replace the organization's billing profile.

     A full replace (PUT) of the editable "Bill to" fields; an omitted field resets to blank.
    `billing_address` (with its required `country`, needed for tax) is the one mandatory member. Editing
    changes only invoices issued **afterwards** — a past invoice snapshotted the buyer block at issue
    time and is never rewritten (docs/34 §1.1). `vat_status` is engine-owned (the validate-not-trust
    flow, §2.3) and is not accepted here. A changed `vat_number` (or a changed billing country with a
    number on file) is checked against the VAT registry **in this request**, bounded to three seconds,
    and the response carries the result: `valid` (VAT is removed on the next invoice where the reverse
    charge applies), `invalid`, or `pending` when the registry did not answer (VAT is charged and the
    number is re-checked daily). A number the registry cannot be asked about (for example a UK number)
    stays `unvalidated`. The save is never refused because a lookup failed. A `vat_number` whose country
    prefix names a different country from `billing_address.country` is refused with `422` (`XI` is
    accepted for `GB`, `EL` for `GR`). Requires `billing.invoice.manage` in the target organization.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (BillingProfileUpdate): Full replace of the editable billing-profile fields (PUT).
            Omitted fields reset to blank. `billing_address` is required (with its required
            `country`); `vat_status` and `updated_at` are not accepted (engine-owned / server-set).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BillingProfile | Error]
    """

    kwargs = _get_kwargs(
        body=body,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: BillingProfileUpdate,
    org_id: UUID | Unset = UNSET,
) -> BillingProfile | Error | None:
    """Replace the organization's billing profile.

     A full replace (PUT) of the editable "Bill to" fields; an omitted field resets to blank.
    `billing_address` (with its required `country`, needed for tax) is the one mandatory member. Editing
    changes only invoices issued **afterwards** — a past invoice snapshotted the buyer block at issue
    time and is never rewritten (docs/34 §1.1). `vat_status` is engine-owned (the validate-not-trust
    flow, §2.3) and is not accepted here. A changed `vat_number` (or a changed billing country with a
    number on file) is checked against the VAT registry **in this request**, bounded to three seconds,
    and the response carries the result: `valid` (VAT is removed on the next invoice where the reverse
    charge applies), `invalid`, or `pending` when the registry did not answer (VAT is charged and the
    number is re-checked daily). A number the registry cannot be asked about (for example a UK number)
    stays `unvalidated`. The save is never refused because a lookup failed. A `vat_number` whose country
    prefix names a different country from `billing_address.country` is refused with `422` (`XI` is
    accepted for `GB`, `EL` for `GR`). Requires `billing.invoice.manage` in the target organization.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (BillingProfileUpdate): Full replace of the editable billing-profile fields (PUT).
            Omitted fields reset to blank. `billing_address` is required (with its required
            `country`); `vat_status` and `updated_at` are not accepted (engine-owned / server-set).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BillingProfile | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
