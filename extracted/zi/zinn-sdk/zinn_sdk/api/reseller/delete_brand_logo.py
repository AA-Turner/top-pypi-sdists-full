from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.brand_logo import BrandLogo
from ...models.delete_brand_logo_purpose import DeleteBrandLogoPurpose
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
    purpose: DeleteBrandLogoPurpose | Unset = DeleteBrandLogoPurpose.PANEL,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    json_purpose: str | Unset = UNSET
    if not isinstance(purpose, Unset):
        json_purpose = purpose.value

    params["purpose"] = json_purpose

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "delete",
        "url": "/v1/branding/logo",
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> BrandLogo | Error | None:
    if response.status_code == 200:
        response_200 = BrandLogo.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[BrandLogo | Error]:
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
    purpose: DeleteBrandLogoPurpose | Unset = DeleteBrandLogoPurpose.PANEL,
) -> Response[BrandLogo | Error]:
    """Stop showing your logo.

     Removes the logo from your panel, your sign-in page and future invoices. Requires `reseller.manage`.

    ⛔ Documents already issued keep theirs, and that is deliberate: a superseded logo is still the logo
    that was printed on last year's invoice.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        purpose (DeleteBrandLogoPurpose | Unset):  Default: DeleteBrandLogoPurpose.PANEL.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BrandLogo | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        purpose=purpose,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    purpose: DeleteBrandLogoPurpose | Unset = DeleteBrandLogoPurpose.PANEL,
) -> BrandLogo | Error | None:
    """Stop showing your logo.

     Removes the logo from your panel, your sign-in page and future invoices. Requires `reseller.manage`.

    ⛔ Documents already issued keep theirs, and that is deliberate: a superseded logo is still the logo
    that was printed on last year's invoice.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        purpose (DeleteBrandLogoPurpose | Unset):  Default: DeleteBrandLogoPurpose.PANEL.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BrandLogo | Error
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
        purpose=purpose,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    purpose: DeleteBrandLogoPurpose | Unset = DeleteBrandLogoPurpose.PANEL,
) -> Response[BrandLogo | Error]:
    """Stop showing your logo.

     Removes the logo from your panel, your sign-in page and future invoices. Requires `reseller.manage`.

    ⛔ Documents already issued keep theirs, and that is deliberate: a superseded logo is still the logo
    that was printed on last year's invoice.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        purpose (DeleteBrandLogoPurpose | Unset):  Default: DeleteBrandLogoPurpose.PANEL.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BrandLogo | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        purpose=purpose,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    purpose: DeleteBrandLogoPurpose | Unset = DeleteBrandLogoPurpose.PANEL,
) -> BrandLogo | Error | None:
    """Stop showing your logo.

     Removes the logo from your panel, your sign-in page and future invoices. Requires `reseller.manage`.

    ⛔ Documents already issued keep theirs, and that is deliberate: a superseded logo is still the logo
    that was printed on last year's invoice.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        purpose (DeleteBrandLogoPurpose | Unset):  Default: DeleteBrandLogoPurpose.PANEL.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BrandLogo | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
            purpose=purpose,
        )
    ).parsed
