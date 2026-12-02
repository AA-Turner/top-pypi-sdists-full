from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_tld_price_history_operation import ListTldPriceHistoryOperation
from ...models.list_tld_price_history_response_200 import ListTldPriceHistoryResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    tld: str,
    *,
    operation: ListTldPriceHistoryOperation | Unset = UNSET,
    limit: int | Unset = 50,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_operation: str | Unset = UNSET
    if not isinstance(operation, Unset):
        json_operation = operation.value

    params["operation"] = json_operation

    params["limit"] = limit

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/domains/tld-pricing/{tld}/history".format(
            tld=quote(str(tld), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListTldPriceHistoryResponse200 | None:
    if response.status_code == 200:
        response_200 = ListTldPriceHistoryResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ListTldPriceHistoryResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    tld: str,
    *,
    client: AuthenticatedClient | Client,
    operation: ListTldPriceHistoryOperation | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[Error | ListTldPriceHistoryResponse200]:
    """What this TLD's price used to be, and who moved it (staff).

     The read half of the pricing history (#1334). It answers the two questions staff actually ask when a
    price looks wrong: **did the registrar move it, or did one of us?** and **what was it before?**

    ⛔ This endpoint exists because the history was built without it, and that made it worthless —
    `TldPriceChange` rows were being written by all three writers with nothing able to read them. A
    model with no surface is the same unfinished feature described flatteringly (CLAUDE.md §2.23).

    Every row carries **both sides** of every number rather than a single value. A series of snapshots
    forces the reader to difference them, which is a subtraction done in two places and therefore wrong
    in one of them.

    ⚠️ `sell_minor_*` is the **effective** price — the staff override when one is set, not the derived
    cost+margin figure. Those differ exactly when somebody has fixed a price, which is the case this
    history most needs to record honestly.

    Requires `plans.view` through a staff org — the read permission, not the write one: requiring
    `plans.edit` would hide the audit trail from the people asked to check it. The registrar wholesale
    is an engine secret (§2.4), which is why this sits under `/v1/admin/` and has no customer-facing
    twin.

    Args:
        tld (str):
        operation (ListTldPriceHistoryOperation | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListTldPriceHistoryResponse200]
    """

    kwargs = _get_kwargs(
        tld=tld,
        operation=operation,
        limit=limit,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    tld: str,
    *,
    client: AuthenticatedClient | Client,
    operation: ListTldPriceHistoryOperation | Unset = UNSET,
    limit: int | Unset = 50,
) -> Error | ListTldPriceHistoryResponse200 | None:
    """What this TLD's price used to be, and who moved it (staff).

     The read half of the pricing history (#1334). It answers the two questions staff actually ask when a
    price looks wrong: **did the registrar move it, or did one of us?** and **what was it before?**

    ⛔ This endpoint exists because the history was built without it, and that made it worthless —
    `TldPriceChange` rows were being written by all three writers with nothing able to read them. A
    model with no surface is the same unfinished feature described flatteringly (CLAUDE.md §2.23).

    Every row carries **both sides** of every number rather than a single value. A series of snapshots
    forces the reader to difference them, which is a subtraction done in two places and therefore wrong
    in one of them.

    ⚠️ `sell_minor_*` is the **effective** price — the staff override when one is set, not the derived
    cost+margin figure. Those differ exactly when somebody has fixed a price, which is the case this
    history most needs to record honestly.

    Requires `plans.view` through a staff org — the read permission, not the write one: requiring
    `plans.edit` would hide the audit trail from the people asked to check it. The registrar wholesale
    is an engine secret (§2.4), which is why this sits under `/v1/admin/` and has no customer-facing
    twin.

    Args:
        tld (str):
        operation (ListTldPriceHistoryOperation | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListTldPriceHistoryResponse200
    """

    return sync_detailed(
        tld=tld,
        client=client,
        operation=operation,
        limit=limit,
    ).parsed


async def asyncio_detailed(
    tld: str,
    *,
    client: AuthenticatedClient | Client,
    operation: ListTldPriceHistoryOperation | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[Error | ListTldPriceHistoryResponse200]:
    """What this TLD's price used to be, and who moved it (staff).

     The read half of the pricing history (#1334). It answers the two questions staff actually ask when a
    price looks wrong: **did the registrar move it, or did one of us?** and **what was it before?**

    ⛔ This endpoint exists because the history was built without it, and that made it worthless —
    `TldPriceChange` rows were being written by all three writers with nothing able to read them. A
    model with no surface is the same unfinished feature described flatteringly (CLAUDE.md §2.23).

    Every row carries **both sides** of every number rather than a single value. A series of snapshots
    forces the reader to difference them, which is a subtraction done in two places and therefore wrong
    in one of them.

    ⚠️ `sell_minor_*` is the **effective** price — the staff override when one is set, not the derived
    cost+margin figure. Those differ exactly when somebody has fixed a price, which is the case this
    history most needs to record honestly.

    Requires `plans.view` through a staff org — the read permission, not the write one: requiring
    `plans.edit` would hide the audit trail from the people asked to check it. The registrar wholesale
    is an engine secret (§2.4), which is why this sits under `/v1/admin/` and has no customer-facing
    twin.

    Args:
        tld (str):
        operation (ListTldPriceHistoryOperation | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListTldPriceHistoryResponse200]
    """

    kwargs = _get_kwargs(
        tld=tld,
        operation=operation,
        limit=limit,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    tld: str,
    *,
    client: AuthenticatedClient | Client,
    operation: ListTldPriceHistoryOperation | Unset = UNSET,
    limit: int | Unset = 50,
) -> Error | ListTldPriceHistoryResponse200 | None:
    """What this TLD's price used to be, and who moved it (staff).

     The read half of the pricing history (#1334). It answers the two questions staff actually ask when a
    price looks wrong: **did the registrar move it, or did one of us?** and **what was it before?**

    ⛔ This endpoint exists because the history was built without it, and that made it worthless —
    `TldPriceChange` rows were being written by all three writers with nothing able to read them. A
    model with no surface is the same unfinished feature described flatteringly (CLAUDE.md §2.23).

    Every row carries **both sides** of every number rather than a single value. A series of snapshots
    forces the reader to difference them, which is a subtraction done in two places and therefore wrong
    in one of them.

    ⚠️ `sell_minor_*` is the **effective** price — the staff override when one is set, not the derived
    cost+margin figure. Those differ exactly when somebody has fixed a price, which is the case this
    history most needs to record honestly.

    Requires `plans.view` through a staff org — the read permission, not the write one: requiring
    `plans.edit` would hide the audit trail from the people asked to check it. The registrar wholesale
    is an engine secret (§2.4), which is why this sits under `/v1/admin/` and has no customer-facing
    twin.

    Args:
        tld (str):
        operation (ListTldPriceHistoryOperation | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListTldPriceHistoryResponse200
    """

    return (
        await asyncio_detailed(
            tld=tld,
            client=client,
            operation=operation,
            limit=limit,
        )
    ).parsed
