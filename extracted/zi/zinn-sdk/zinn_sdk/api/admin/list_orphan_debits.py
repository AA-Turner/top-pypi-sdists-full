from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_orphan_debits_response_200 import ListOrphanDebitsResponse200
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/orphan-debits",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListOrphanDebitsResponse200 | None:
    if response.status_code == 200:
        response_200 = ListOrphanDebitsResponse200.from_dict(response.json())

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
) -> Response[Error | ListOrphanDebitsResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ListOrphanDebitsResponse200]:
    """Every unresolved orphan wallet debit (credit taken, no payment recorded) — staff queue.

     DAY-0351 / X173 R2. A wallet debit keyed to an order whose matching payment was never recorded is
    NEVER repaired by itself; this is the queue staff decide from (one row per debit, across orgs, last
    60 days; a debit with a resolution is gone from it). Requires staff + `billing.entitlement.manage`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListOrphanDebitsResponse200]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | ListOrphanDebitsResponse200 | None:
    """Every unresolved orphan wallet debit (credit taken, no payment recorded) — staff queue.

     DAY-0351 / X173 R2. A wallet debit keyed to an order whose matching payment was never recorded is
    NEVER repaired by itself; this is the queue staff decide from (one row per debit, across orgs, last
    60 days; a debit with a resolution is gone from it). Requires staff + `billing.entitlement.manage`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListOrphanDebitsResponse200
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ListOrphanDebitsResponse200]:
    """Every unresolved orphan wallet debit (credit taken, no payment recorded) — staff queue.

     DAY-0351 / X173 R2. A wallet debit keyed to an order whose matching payment was never recorded is
    NEVER repaired by itself; this is the queue staff decide from (one row per debit, across orgs, last
    60 days; a debit with a resolution is gone from it). Requires staff + `billing.entitlement.manage`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListOrphanDebitsResponse200]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | ListOrphanDebitsResponse200 | None:
    """Every unresolved orphan wallet debit (credit taken, no payment recorded) — staff queue.

     DAY-0351 / X173 R2. A wallet debit keyed to an order whose matching payment was never recorded is
    NEVER repaired by itself; this is the queue staff decide from (one row per debit, across orgs, last
    60 days; a debit with a resolution is gone from it). Requires staff + `billing.entitlement.manage`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListOrphanDebitsResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
