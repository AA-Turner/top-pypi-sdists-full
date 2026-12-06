from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.reseller_brand import ResellerBrand
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "delete",
        "url": "/v1/reseller/brand",
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | ResellerBrand | None:
    if response.status_code == 200:
        response_200 = ResellerBrand.from_dict(response.json())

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

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ResellerBrand]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | ResellerBrand]:
    """Remove your brand, so your clients see the unbranded panel again.

     Deletes your brand. Requires `reseller.manage`. Your clients' panels, e-mails and invoices go back
    to the unbranded identity at once (`GET /v1/branding` answers `is_white_label: false` for them).
    Your custom menu links are kept.

    Not gated on white-label being on your plan: a reseller whose plan lost it can still clear what it
    set.

    ⛔ Refused with 409 while a panel address (or a pending claim for one) or a sending domain is
    attached: those are live at the edge and at the mail provider, and their own `DELETE` endpoints
    release them. Remove them first. The neutral `<brand>.clientsitepanel.com` address we give every
    brand is not one of them: it is released with the brand.

    Idempotent: with no brand it answers 200 with `configured: false`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ResellerBrand]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Error | ResellerBrand | None:
    """Remove your brand, so your clients see the unbranded panel again.

     Deletes your brand. Requires `reseller.manage`. Your clients' panels, e-mails and invoices go back
    to the unbranded identity at once (`GET /v1/branding` answers `is_white_label: false` for them).
    Your custom menu links are kept.

    Not gated on white-label being on your plan: a reseller whose plan lost it can still clear what it
    set.

    ⛔ Refused with 409 while a panel address (or a pending claim for one) or a sending domain is
    attached: those are live at the edge and at the mail provider, and their own `DELETE` endpoints
    release them. Remove them first. The neutral `<brand>.clientsitepanel.com` address we give every
    brand is not one of them: it is released with the brand.

    Idempotent: with no brand it answers 200 with `configured: false`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ResellerBrand
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | ResellerBrand]:
    """Remove your brand, so your clients see the unbranded panel again.

     Deletes your brand. Requires `reseller.manage`. Your clients' panels, e-mails and invoices go back
    to the unbranded identity at once (`GET /v1/branding` answers `is_white_label: false` for them).
    Your custom menu links are kept.

    Not gated on white-label being on your plan: a reseller whose plan lost it can still clear what it
    set.

    ⛔ Refused with 409 while a panel address (or a pending claim for one) or a sending domain is
    attached: those are live at the edge and at the mail provider, and their own `DELETE` endpoints
    release them. Remove them first. The neutral `<brand>.clientsitepanel.com` address we give every
    brand is not one of them: it is released with the brand.

    Idempotent: with no brand it answers 200 with `configured: false`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ResellerBrand]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Error | ResellerBrand | None:
    """Remove your brand, so your clients see the unbranded panel again.

     Deletes your brand. Requires `reseller.manage`. Your clients' panels, e-mails and invoices go back
    to the unbranded identity at once (`GET /v1/branding` answers `is_white_label: false` for them).
    Your custom menu links are kept.

    Not gated on white-label being on your plan: a reseller whose plan lost it can still clear what it
    set.

    ⛔ Refused with 409 while a panel address (or a pending claim for one) or a sending domain is
    attached: those are live at the edge and at the mail provider, and their own `DELETE` endpoints
    release them. Remove them first. The neutral `<brand>.clientsitepanel.com` address we give every
    brand is not one of them: it is released with the brand.

    Idempotent: with no brand it answers 200 with `configured: false`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ResellerBrand
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
        )
    ).parsed
