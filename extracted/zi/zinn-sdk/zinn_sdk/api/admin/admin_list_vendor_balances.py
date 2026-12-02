from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.vendor_balance_list import VendorBalanceList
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
        "url": "/v1/admin/vendor-balances",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | VendorBalanceList | None:
    if response.status_code == 200:
        response_200 = VendorBalanceList.from_dict(response.json())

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
) -> Response[Error | VendorBalanceList]:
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
) -> Response[Error | VendorBalanceList]:
    """What is left on the prepaid accounts that fund provisioning (staff).

     Every `addWeb`/`addDomain` debits the upstream hosting balance the moment it runs, and a `402` is a
    hard provisioning failure the customer sees. This is the operator half of a provisioning alert, not
    a finance page: the Prometheus rule wakes somebody, and this is where they look.

    It reports the **same cached figure the alert fired on** rather than taking its own reading — a
    screen that disagrees with the alert that sent you to it is worse than no screen. `?refresh=1`
    forces a live read for the operator who has just topped up; deliberately opt-in, so the default path
    never spends a vendor round trip per page view.

    ⛔ **There is no currency field, and that is not an omission.** the platform answers `{"balance":
    "0.00"}` with no currency, so `raw` is the vendor's own string verbatim and `amount` is that string
    read as a plain number — `null` when it could not be, which is a different fact from zero and must
    never render as one. Naming a currency here would be the guess money handling exists to forbid.
    Requires staff + `platform.provider_accounts.manage`.

    Args:
        refresh (bool | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | VendorBalanceList]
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
) -> Error | VendorBalanceList | None:
    """What is left on the prepaid accounts that fund provisioning (staff).

     Every `addWeb`/`addDomain` debits the upstream hosting balance the moment it runs, and a `402` is a
    hard provisioning failure the customer sees. This is the operator half of a provisioning alert, not
    a finance page: the Prometheus rule wakes somebody, and this is where they look.

    It reports the **same cached figure the alert fired on** rather than taking its own reading — a
    screen that disagrees with the alert that sent you to it is worse than no screen. `?refresh=1`
    forces a live read for the operator who has just topped up; deliberately opt-in, so the default path
    never spends a vendor round trip per page view.

    ⛔ **There is no currency field, and that is not an omission.** the platform answers `{"balance":
    "0.00"}` with no currency, so `raw` is the vendor's own string verbatim and `amount` is that string
    read as a plain number — `null` when it could not be, which is a different fact from zero and must
    never render as one. Naming a currency here would be the guess money handling exists to forbid.
    Requires staff + `platform.provider_accounts.manage`.

    Args:
        refresh (bool | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | VendorBalanceList
    """

    return sync_detailed(
        client=client,
        refresh=refresh,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    refresh: bool | Unset = UNSET,
) -> Response[Error | VendorBalanceList]:
    """What is left on the prepaid accounts that fund provisioning (staff).

     Every `addWeb`/`addDomain` debits the upstream hosting balance the moment it runs, and a `402` is a
    hard provisioning failure the customer sees. This is the operator half of a provisioning alert, not
    a finance page: the Prometheus rule wakes somebody, and this is where they look.

    It reports the **same cached figure the alert fired on** rather than taking its own reading — a
    screen that disagrees with the alert that sent you to it is worse than no screen. `?refresh=1`
    forces a live read for the operator who has just topped up; deliberately opt-in, so the default path
    never spends a vendor round trip per page view.

    ⛔ **There is no currency field, and that is not an omission.** the platform answers `{"balance":
    "0.00"}` with no currency, so `raw` is the vendor's own string verbatim and `amount` is that string
    read as a plain number — `null` when it could not be, which is a different fact from zero and must
    never render as one. Naming a currency here would be the guess money handling exists to forbid.
    Requires staff + `platform.provider_accounts.manage`.

    Args:
        refresh (bool | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | VendorBalanceList]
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
) -> Error | VendorBalanceList | None:
    """What is left on the prepaid accounts that fund provisioning (staff).

     Every `addWeb`/`addDomain` debits the upstream hosting balance the moment it runs, and a `402` is a
    hard provisioning failure the customer sees. This is the operator half of a provisioning alert, not
    a finance page: the Prometheus rule wakes somebody, and this is where they look.

    It reports the **same cached figure the alert fired on** rather than taking its own reading — a
    screen that disagrees with the alert that sent you to it is worse than no screen. `?refresh=1`
    forces a live read for the operator who has just topped up; deliberately opt-in, so the default path
    never spends a vendor round trip per page view.

    ⛔ **There is no currency field, and that is not an omission.** the platform answers `{"balance":
    "0.00"}` with no currency, so `raw` is the vendor's own string verbatim and `amount` is that string
    read as a plain number — `null` when it could not be, which is a different fact from zero and must
    never render as one. Naming a currency here would be the guess money handling exists to forbid.
    Requires staff + `platform.provider_accounts.manage`.

    Args:
        refresh (bool | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | VendorBalanceList
    """

    return (
        await asyncio_detailed(
            client=client,
            refresh=refresh,
        )
    ).parsed
