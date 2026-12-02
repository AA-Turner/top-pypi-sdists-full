from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_payout_method_list import AdminPayoutMethodList
from ...models.error import Error
from ...models.list_admin_marketplace_payout_methods_state import ListAdminMarketplacePayoutMethodsState
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    state: ListAdminMarketplacePayoutMethodsState | Unset = UNSET,
    vendor_id: UUID | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_state: str | Unset = UNSET
    if not isinstance(state, Unset):
        json_state = state.value

    params["state"] = json_state

    json_vendor_id: str | Unset = UNSET
    if not isinstance(vendor_id, Unset):
        json_vendor_id = str(vendor_id)
    params["vendor_id"] = json_vendor_id

    params["cursor"] = cursor

    params["limit"] = limit

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/marketplace/payout-methods",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminPayoutMethodList | Error | None:
    if response.status_code == 200:
        response_200 = AdminPayoutMethodList.from_dict(response.json())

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
) -> Response[AdminPayoutMethodList | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    state: ListAdminMarketplacePayoutMethodsState | Unset = UNSET,
    vendor_id: UUID | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[AdminPayoutMethodList | Error]:
    """Payout destinations awaiting a staff decision.

     ⛔⛔ **Without this, `reviewMarketplacePayoutMethod` could not be performed by anyone** (D14371). That
    review is keyed on a `VendorPayoutMethod` id, and the only endpoint returning one was
    `listMarketplaceVendorPayoutMethods` — org-scoped to the **seller**, so a reviewer got their own
    staff org's destinations, i.e. none.

    ⛔ That mattered more than an ordinary missing screen. docs/82 §7d records the owner ruling that
    wallet whitelisting stays off, and then the consequence: §7c *"is now the only thing standing where
    the provider's control used to be"*. The one control left on where money goes was unreachable — and
    nothing was red, because the review's tests construct the id directly.

    `?state=` defaults to **pending_review**, because that is the queue: a reviewer asks *"what is
    waiting for me"*, and answering with every destination ever proposed buries it. `all` is the full
    history.

    ⛔ Destinations are **masked** here as everywhere. A reviewer decides from the proof document, opened
    through the audited, separately-permissioned document endpoint — never from an address on a list
    screen.

    Args:
        state (ListAdminMarketplacePayoutMethodsState | Unset):
        vendor_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminPayoutMethodList | Error]
    """

    kwargs = _get_kwargs(
        state=state,
        vendor_id=vendor_id,
        cursor=cursor,
        limit=limit,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    state: ListAdminMarketplacePayoutMethodsState | Unset = UNSET,
    vendor_id: UUID | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> AdminPayoutMethodList | Error | None:
    """Payout destinations awaiting a staff decision.

     ⛔⛔ **Without this, `reviewMarketplacePayoutMethod` could not be performed by anyone** (D14371). That
    review is keyed on a `VendorPayoutMethod` id, and the only endpoint returning one was
    `listMarketplaceVendorPayoutMethods` — org-scoped to the **seller**, so a reviewer got their own
    staff org's destinations, i.e. none.

    ⛔ That mattered more than an ordinary missing screen. docs/82 §7d records the owner ruling that
    wallet whitelisting stays off, and then the consequence: §7c *"is now the only thing standing where
    the provider's control used to be"*. The one control left on where money goes was unreachable — and
    nothing was red, because the review's tests construct the id directly.

    `?state=` defaults to **pending_review**, because that is the queue: a reviewer asks *"what is
    waiting for me"*, and answering with every destination ever proposed buries it. `all` is the full
    history.

    ⛔ Destinations are **masked** here as everywhere. A reviewer decides from the proof document, opened
    through the audited, separately-permissioned document endpoint — never from an address on a list
    screen.

    Args:
        state (ListAdminMarketplacePayoutMethodsState | Unset):
        vendor_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminPayoutMethodList | Error
    """

    return sync_detailed(
        client=client,
        state=state,
        vendor_id=vendor_id,
        cursor=cursor,
        limit=limit,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    state: ListAdminMarketplacePayoutMethodsState | Unset = UNSET,
    vendor_id: UUID | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[AdminPayoutMethodList | Error]:
    """Payout destinations awaiting a staff decision.

     ⛔⛔ **Without this, `reviewMarketplacePayoutMethod` could not be performed by anyone** (D14371). That
    review is keyed on a `VendorPayoutMethod` id, and the only endpoint returning one was
    `listMarketplaceVendorPayoutMethods` — org-scoped to the **seller**, so a reviewer got their own
    staff org's destinations, i.e. none.

    ⛔ That mattered more than an ordinary missing screen. docs/82 §7d records the owner ruling that
    wallet whitelisting stays off, and then the consequence: §7c *"is now the only thing standing where
    the provider's control used to be"*. The one control left on where money goes was unreachable — and
    nothing was red, because the review's tests construct the id directly.

    `?state=` defaults to **pending_review**, because that is the queue: a reviewer asks *"what is
    waiting for me"*, and answering with every destination ever proposed buries it. `all` is the full
    history.

    ⛔ Destinations are **masked** here as everywhere. A reviewer decides from the proof document, opened
    through the audited, separately-permissioned document endpoint — never from an address on a list
    screen.

    Args:
        state (ListAdminMarketplacePayoutMethodsState | Unset):
        vendor_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminPayoutMethodList | Error]
    """

    kwargs = _get_kwargs(
        state=state,
        vendor_id=vendor_id,
        cursor=cursor,
        limit=limit,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    state: ListAdminMarketplacePayoutMethodsState | Unset = UNSET,
    vendor_id: UUID | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> AdminPayoutMethodList | Error | None:
    """Payout destinations awaiting a staff decision.

     ⛔⛔ **Without this, `reviewMarketplacePayoutMethod` could not be performed by anyone** (D14371). That
    review is keyed on a `VendorPayoutMethod` id, and the only endpoint returning one was
    `listMarketplaceVendorPayoutMethods` — org-scoped to the **seller**, so a reviewer got their own
    staff org's destinations, i.e. none.

    ⛔ That mattered more than an ordinary missing screen. docs/82 §7d records the owner ruling that
    wallet whitelisting stays off, and then the consequence: §7c *"is now the only thing standing where
    the provider's control used to be"*. The one control left on where money goes was unreachable — and
    nothing was red, because the review's tests construct the id directly.

    `?state=` defaults to **pending_review**, because that is the queue: a reviewer asks *"what is
    waiting for me"*, and answering with every destination ever proposed buries it. `all` is the full
    history.

    ⛔ Destinations are **masked** here as everywhere. A reviewer decides from the proof document, opened
    through the audited, separately-permissioned document endpoint — never from an address on a list
    screen.

    Args:
        state (ListAdminMarketplacePayoutMethodsState | Unset):
        vendor_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminPayoutMethodList | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            state=state,
            vendor_id=vendor_id,
            cursor=cursor,
            limit=limit,
        )
    ).parsed
