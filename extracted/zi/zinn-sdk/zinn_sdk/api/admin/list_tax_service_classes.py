from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.tax_service_class_list import TaxServiceClassList
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/accounting/tax/service-classes",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | TaxServiceClassList | None:
    if response.status_code == 200:
        response_200 = TaxServiceClassList.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | TaxServiceClassList]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | TaxServiceClassList]:
    """What kind of supply each sellable thing is, for VAT (staff).

     Ruling 5's tick box (`docs/34` §2.1a, #1480). Each sellable thing is either an **electronically
    supplied** service — taxed where the *customer* belongs, declared on the non-Union OSS return — or a
    **general service** a human performs, taxed where *we* belong and declared on the UK return. Same
    buyer, same day, different return.

    ⛔ **Every sellable thing is listed, classified or not.** Returning only the rows that exist would
    answer "all classified" on an empty table, which is the same absence-is-invisible failure the
    coverage report exists for. `unclassified` names the ones that will **refuse a sale** once a tax
    registration is in force, because a supply we cannot classify is a supply we cannot put on a return.

    ⛔ Marketplace listing types appear with `editable: false`. Their classification lives on the listing
    type (`docs/78` §4.1) and is edited on the marketplace catalogue screen; a second writable copy here
    would let one supply's VAT treatment be two answers.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TaxServiceClassList]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | TaxServiceClassList | None:
    """What kind of supply each sellable thing is, for VAT (staff).

     Ruling 5's tick box (`docs/34` §2.1a, #1480). Each sellable thing is either an **electronically
    supplied** service — taxed where the *customer* belongs, declared on the non-Union OSS return — or a
    **general service** a human performs, taxed where *we* belong and declared on the UK return. Same
    buyer, same day, different return.

    ⛔ **Every sellable thing is listed, classified or not.** Returning only the rows that exist would
    answer "all classified" on an empty table, which is the same absence-is-invisible failure the
    coverage report exists for. `unclassified` names the ones that will **refuse a sale** once a tax
    registration is in force, because a supply we cannot classify is a supply we cannot put on a return.

    ⛔ Marketplace listing types appear with `editable: false`. Their classification lives on the listing
    type (`docs/78` §4.1) and is edited on the marketplace catalogue screen; a second writable copy here
    would let one supply's VAT treatment be two answers.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TaxServiceClassList
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | TaxServiceClassList]:
    """What kind of supply each sellable thing is, for VAT (staff).

     Ruling 5's tick box (`docs/34` §2.1a, #1480). Each sellable thing is either an **electronically
    supplied** service — taxed where the *customer* belongs, declared on the non-Union OSS return — or a
    **general service** a human performs, taxed where *we* belong and declared on the UK return. Same
    buyer, same day, different return.

    ⛔ **Every sellable thing is listed, classified or not.** Returning only the rows that exist would
    answer "all classified" on an empty table, which is the same absence-is-invisible failure the
    coverage report exists for. `unclassified` names the ones that will **refuse a sale** once a tax
    registration is in force, because a supply we cannot classify is a supply we cannot put on a return.

    ⛔ Marketplace listing types appear with `editable: false`. Their classification lives on the listing
    type (`docs/78` §4.1) and is edited on the marketplace catalogue screen; a second writable copy here
    would let one supply's VAT treatment be two answers.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TaxServiceClassList]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | TaxServiceClassList | None:
    """What kind of supply each sellable thing is, for VAT (staff).

     Ruling 5's tick box (`docs/34` §2.1a, #1480). Each sellable thing is either an **electronically
    supplied** service — taxed where the *customer* belongs, declared on the non-Union OSS return — or a
    **general service** a human performs, taxed where *we* belong and declared on the UK return. Same
    buyer, same day, different return.

    ⛔ **Every sellable thing is listed, classified or not.** Returning only the rows that exist would
    answer "all classified" on an empty table, which is the same absence-is-invisible failure the
    coverage report exists for. `unclassified` names the ones that will **refuse a sale** once a tax
    registration is in force, because a supply we cannot classify is a supply we cannot put on a return.

    ⛔ Marketplace listing types appear with `editable: false`. Their classification lives on the listing
    type (`docs/78` §4.1) and is edited on the marketplace catalogue screen; a second writable copy here
    would let one supply's VAT treatment be two answers.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TaxServiceClassList
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
