from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_mrr_breakdown_customers import AdminMrrBreakdownCustomers
from ...models.error import Error
from ...models.list_admin_mrr_breakdown_customers_source import ListAdminMrrBreakdownCustomersSource
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    source: ListAdminMrrBreakdownCustomersSource,
    line: str,
    item: str | Unset = UNSET,
    trials: bool | Unset = UNSET,
    offset: int | Unset = UNSET,
    limit: int | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_source = source.value
    params["source"] = json_source

    params["line"] = line

    params["item"] = item

    params["trials"] = trials

    params["offset"] = offset

    params["limit"] = limit

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/mrr/breakdown/customers",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminMrrBreakdownCustomers | Error | None:
    if response.status_code == 200:
        response_200 = AdminMrrBreakdownCustomers.from_dict(response.json())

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
) -> Response[AdminMrrBreakdownCustomers | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    source: ListAdminMrrBreakdownCustomersSource,
    line: str,
    item: str | Unset = UNSET,
    trials: bool | Unset = UNSET,
    offset: int | Unset = UNSET,
    limit: int | Unset = UNSET,
) -> Response[AdminMrrBreakdownCustomers | Error]:
    """Who has one line (or item) of the MRR breakdown, on what, paying what, and how.

     The drill-down of `GET /v1/admin/mrr/breakdown` (DAY-0882): one row per counted subscription, charge
    or domain (or, with `trials=true`, per active trial) of the line `line` from source `source`,
    optionally narrowed to `item`. `method` is the gateway of the organisation's auto-renew mandate,
    else `manual` (invoice, bank, crypto, credit), or `trial`. Paginated by `offset`/`limit` (at most
    100 a page). Staff only.

    Args:
        source (ListAdminMrrBreakdownCustomersSource):
        line (str):
        item (str | Unset):
        trials (bool | Unset):
        offset (int | Unset):
        limit (int | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminMrrBreakdownCustomers | Error]
    """

    kwargs = _get_kwargs(
        source=source,
        line=line,
        item=item,
        trials=trials,
        offset=offset,
        limit=limit,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    source: ListAdminMrrBreakdownCustomersSource,
    line: str,
    item: str | Unset = UNSET,
    trials: bool | Unset = UNSET,
    offset: int | Unset = UNSET,
    limit: int | Unset = UNSET,
) -> AdminMrrBreakdownCustomers | Error | None:
    """Who has one line (or item) of the MRR breakdown, on what, paying what, and how.

     The drill-down of `GET /v1/admin/mrr/breakdown` (DAY-0882): one row per counted subscription, charge
    or domain (or, with `trials=true`, per active trial) of the line `line` from source `source`,
    optionally narrowed to `item`. `method` is the gateway of the organisation's auto-renew mandate,
    else `manual` (invoice, bank, crypto, credit), or `trial`. Paginated by `offset`/`limit` (at most
    100 a page). Staff only.

    Args:
        source (ListAdminMrrBreakdownCustomersSource):
        line (str):
        item (str | Unset):
        trials (bool | Unset):
        offset (int | Unset):
        limit (int | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminMrrBreakdownCustomers | Error
    """

    return sync_detailed(
        client=client,
        source=source,
        line=line,
        item=item,
        trials=trials,
        offset=offset,
        limit=limit,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    source: ListAdminMrrBreakdownCustomersSource,
    line: str,
    item: str | Unset = UNSET,
    trials: bool | Unset = UNSET,
    offset: int | Unset = UNSET,
    limit: int | Unset = UNSET,
) -> Response[AdminMrrBreakdownCustomers | Error]:
    """Who has one line (or item) of the MRR breakdown, on what, paying what, and how.

     The drill-down of `GET /v1/admin/mrr/breakdown` (DAY-0882): one row per counted subscription, charge
    or domain (or, with `trials=true`, per active trial) of the line `line` from source `source`,
    optionally narrowed to `item`. `method` is the gateway of the organisation's auto-renew mandate,
    else `manual` (invoice, bank, crypto, credit), or `trial`. Paginated by `offset`/`limit` (at most
    100 a page). Staff only.

    Args:
        source (ListAdminMrrBreakdownCustomersSource):
        line (str):
        item (str | Unset):
        trials (bool | Unset):
        offset (int | Unset):
        limit (int | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminMrrBreakdownCustomers | Error]
    """

    kwargs = _get_kwargs(
        source=source,
        line=line,
        item=item,
        trials=trials,
        offset=offset,
        limit=limit,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    source: ListAdminMrrBreakdownCustomersSource,
    line: str,
    item: str | Unset = UNSET,
    trials: bool | Unset = UNSET,
    offset: int | Unset = UNSET,
    limit: int | Unset = UNSET,
) -> AdminMrrBreakdownCustomers | Error | None:
    """Who has one line (or item) of the MRR breakdown, on what, paying what, and how.

     The drill-down of `GET /v1/admin/mrr/breakdown` (DAY-0882): one row per counted subscription, charge
    or domain (or, with `trials=true`, per active trial) of the line `line` from source `source`,
    optionally narrowed to `item`. `method` is the gateway of the organisation's auto-renew mandate,
    else `manual` (invoice, bank, crypto, credit), or `trial`. Paginated by `offset`/`limit` (at most
    100 a page). Staff only.

    Args:
        source (ListAdminMrrBreakdownCustomersSource):
        line (str):
        item (str | Unset):
        trials (bool | Unset):
        offset (int | Unset):
        limit (int | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminMrrBreakdownCustomers | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            source=source,
            line=line,
            item=item,
            trials=trials,
            offset=offset,
            limit=limit,
        )
    ).parsed
