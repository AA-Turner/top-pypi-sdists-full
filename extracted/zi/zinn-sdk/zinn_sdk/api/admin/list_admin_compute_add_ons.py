from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_admin_compute_add_ons_response_200 import ListAdminComputeAddOnsResponse200
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/compute/add-ons",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListAdminComputeAddOnsResponse200 | None:
    if response.status_code == 200:
        response_200 = ListAdminComputeAddOnsResponse200.from_dict(response.json())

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
) -> Response[Error | ListAdminComputeAddOnsResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ListAdminComputeAddOnsResponse200]:
    """The compute add-on line ledger — price, our cost, margin, active count.

     The **operator** view of the add-on catalogue, and the one place the sell price and our vendor cost
    sit side by side.

    ⛔⛔ **Staff-only precisely because of the cost column.** The customer route `/v1/compute/add-ons` has
    no cost field at all — a vendor's cost rendered beside a sell price is a margin leak, the same
    reason `ComputeSpec` carries no price.

    ⛔⛔ **`cost_minor: null` and `cost_minor: 0` mean different things and must not be collapsed by a
    client.** `null` is *we have not measured this*; `0` is *there is no vendor invoice* — either
    because nothing is bought (`bare`) or because the cost is our own people's time (`managed`).
    `cost_note` says which. A margin column that treated an unmeasured cost as zero would report 100%
    margin on every unpriced row and look healthiest exactly where it knows least.

    ⛔ `active` is counted on a `BYPASSRLS` connection across all organisations, and `active_scope` names
    that instrument in the response — a count of a tenant-scoped table is an answer with its question
    deleted unless the scope travels with it. Requires staff `customer.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListAdminComputeAddOnsResponse200]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | ListAdminComputeAddOnsResponse200 | None:
    """The compute add-on line ledger — price, our cost, margin, active count.

     The **operator** view of the add-on catalogue, and the one place the sell price and our vendor cost
    sit side by side.

    ⛔⛔ **Staff-only precisely because of the cost column.** The customer route `/v1/compute/add-ons` has
    no cost field at all — a vendor's cost rendered beside a sell price is a margin leak, the same
    reason `ComputeSpec` carries no price.

    ⛔⛔ **`cost_minor: null` and `cost_minor: 0` mean different things and must not be collapsed by a
    client.** `null` is *we have not measured this*; `0` is *there is no vendor invoice* — either
    because nothing is bought (`bare`) or because the cost is our own people's time (`managed`).
    `cost_note` says which. A margin column that treated an unmeasured cost as zero would report 100%
    margin on every unpriced row and look healthiest exactly where it knows least.

    ⛔ `active` is counted on a `BYPASSRLS` connection across all organisations, and `active_scope` names
    that instrument in the response — a count of a tenant-scoped table is an answer with its question
    deleted unless the scope travels with it. Requires staff `customer.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListAdminComputeAddOnsResponse200
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ListAdminComputeAddOnsResponse200]:
    """The compute add-on line ledger — price, our cost, margin, active count.

     The **operator** view of the add-on catalogue, and the one place the sell price and our vendor cost
    sit side by side.

    ⛔⛔ **Staff-only precisely because of the cost column.** The customer route `/v1/compute/add-ons` has
    no cost field at all — a vendor's cost rendered beside a sell price is a margin leak, the same
    reason `ComputeSpec` carries no price.

    ⛔⛔ **`cost_minor: null` and `cost_minor: 0` mean different things and must not be collapsed by a
    client.** `null` is *we have not measured this*; `0` is *there is no vendor invoice* — either
    because nothing is bought (`bare`) or because the cost is our own people's time (`managed`).
    `cost_note` says which. A margin column that treated an unmeasured cost as zero would report 100%
    margin on every unpriced row and look healthiest exactly where it knows least.

    ⛔ `active` is counted on a `BYPASSRLS` connection across all organisations, and `active_scope` names
    that instrument in the response — a count of a tenant-scoped table is an answer with its question
    deleted unless the scope travels with it. Requires staff `customer.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListAdminComputeAddOnsResponse200]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | ListAdminComputeAddOnsResponse200 | None:
    """The compute add-on line ledger — price, our cost, margin, active count.

     The **operator** view of the add-on catalogue, and the one place the sell price and our vendor cost
    sit side by side.

    ⛔⛔ **Staff-only precisely because of the cost column.** The customer route `/v1/compute/add-ons` has
    no cost field at all — a vendor's cost rendered beside a sell price is a margin leak, the same
    reason `ComputeSpec` carries no price.

    ⛔⛔ **`cost_minor: null` and `cost_minor: 0` mean different things and must not be collapsed by a
    client.** `null` is *we have not measured this*; `0` is *there is no vendor invoice* — either
    because nothing is bought (`bare`) or because the cost is our own people's time (`managed`).
    `cost_note` says which. A margin column that treated an unmeasured cost as zero would report 100%
    margin on every unpriced row and look healthiest exactly where it knows least.

    ⛔ `active` is counted on a `BYPASSRLS` connection across all organisations, and `active_scope` names
    that instrument in the response — a count of a tenant-scoped table is an answer with its question
    deleted unless the scope travels with it. Requires staff `customer.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListAdminComputeAddOnsResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
