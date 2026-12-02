from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.vendor_spend_list import VendorSpendList
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    refresh: bool | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["refresh"] = refresh

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/vendor-spend",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | VendorSpendList | None:
    if response.status_code == 200:
        response_200 = VendorSpendList.from_dict(response.json())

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


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | VendorSpendList]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    refresh: bool | Unset = UNSET,
) -> Response[Error | VendorSpendList]:
    """What each of our vendor accounts has cost this month, against its budget (staff).

     The provider-side budget alarm. One row per platform vendor account whose adapter can state month-
    to-date spend (Hetzner: an estimate from the live inventory and rate card, since Hetzner has no
    billing API; Vultr: its own pending charges), with the budget set on the account. It is the **same
    cached reading** the `VendorAccountBudgetNearlySpent` (80 %) and `VendorAccountBudgetExceeded` (100
    %) alerts fire on. Disabled accounts are included — anything still running on them keeps billing.
    Each row also says whether the spend is GROWTH (new paying servers) or a RUNAWAY (machines with no
    paying owner, listed). The budget is ALERT-ONLY: nothing caps, blocks or slows an order on it (owner
    ruling 2026-10-24). `?refresh=1` forces a live read. Requires staff +
    `platform.provider_accounts.manage`.

    Args:
        refresh (bool | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | VendorSpendList]
    """

    kwargs = _get_kwargs(
        refresh=refresh,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    refresh: bool | Unset = UNSET,
) -> Error | VendorSpendList | None:
    """What each of our vendor accounts has cost this month, against its budget (staff).

     The provider-side budget alarm. One row per platform vendor account whose adapter can state month-
    to-date spend (Hetzner: an estimate from the live inventory and rate card, since Hetzner has no
    billing API; Vultr: its own pending charges), with the budget set on the account. It is the **same
    cached reading** the `VendorAccountBudgetNearlySpent` (80 %) and `VendorAccountBudgetExceeded` (100
    %) alerts fire on. Disabled accounts are included — anything still running on them keeps billing.
    Each row also says whether the spend is GROWTH (new paying servers) or a RUNAWAY (machines with no
    paying owner, listed). The budget is ALERT-ONLY: nothing caps, blocks or slows an order on it (owner
    ruling 2026-10-24). `?refresh=1` forces a live read. Requires staff +
    `platform.provider_accounts.manage`.

    Args:
        refresh (bool | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | VendorSpendList
    """

    return sync_detailed(
        client=client,
        refresh=refresh,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    refresh: bool | Unset = UNSET,
) -> Response[Error | VendorSpendList]:
    """What each of our vendor accounts has cost this month, against its budget (staff).

     The provider-side budget alarm. One row per platform vendor account whose adapter can state month-
    to-date spend (Hetzner: an estimate from the live inventory and rate card, since Hetzner has no
    billing API; Vultr: its own pending charges), with the budget set on the account. It is the **same
    cached reading** the `VendorAccountBudgetNearlySpent` (80 %) and `VendorAccountBudgetExceeded` (100
    %) alerts fire on. Disabled accounts are included — anything still running on them keeps billing.
    Each row also says whether the spend is GROWTH (new paying servers) or a RUNAWAY (machines with no
    paying owner, listed). The budget is ALERT-ONLY: nothing caps, blocks or slows an order on it (owner
    ruling 2026-10-24). `?refresh=1` forces a live read. Requires staff +
    `platform.provider_accounts.manage`.

    Args:
        refresh (bool | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | VendorSpendList]
    """

    kwargs = _get_kwargs(
        refresh=refresh,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    refresh: bool | Unset = UNSET,
) -> Error | VendorSpendList | None:
    """What each of our vendor accounts has cost this month, against its budget (staff).

     The provider-side budget alarm. One row per platform vendor account whose adapter can state month-
    to-date spend (Hetzner: an estimate from the live inventory and rate card, since Hetzner has no
    billing API; Vultr: its own pending charges), with the budget set on the account. It is the **same
    cached reading** the `VendorAccountBudgetNearlySpent` (80 %) and `VendorAccountBudgetExceeded` (100
    %) alerts fire on. Disabled accounts are included — anything still running on them keeps billing.
    Each row also says whether the spend is GROWTH (new paying servers) or a RUNAWAY (machines with no
    paying owner, listed). The budget is ALERT-ONLY: nothing caps, blocks or slows an order on it (owner
    ruling 2026-10-24). `?refresh=1` forces a live read. Requires staff +
    `platform.provider_accounts.manage`.

    Args:
        refresh (bool | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | VendorSpendList
    """

    return (
        await asyncio_detailed(
            client=client,
            refresh=refresh,
        )
    ).parsed
