from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.marketplace_ledger import MarketplaceLedger
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["cursor"] = cursor

    params["limit"] = limit

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/marketplace/vendor/ledger",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MarketplaceLedger | None:
    if response.status_code == 200:
        response_200 = MarketplaceLedger.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | MarketplaceLedger]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[Error | MarketplaceLedger]:
    """What the seller is owed, and what is still being held.

     "Funds are held securely by Zinn® until the buyer accepts delivery" (docs/82 §1) is a promise to two
    people, and the seller is the one who needs to watch it — a balance they cannot see is
    indistinguishable from not being paid.

    The three balance figures are computed over every entry by the database, not summed from `data`.
    They are kept separate rather than netted because they answer different questions: `pending` is what
    no buyer has accepted yet, `released` is what the next weekly payout run will pay, `paid` is
    history.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceLedger]
    """

    kwargs = _get_kwargs(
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
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Error | MarketplaceLedger | None:
    """What the seller is owed, and what is still being held.

     "Funds are held securely by Zinn® until the buyer accepts delivery" (docs/82 §1) is a promise to two
    people, and the seller is the one who needs to watch it — a balance they cannot see is
    indistinguishable from not being paid.

    The three balance figures are computed over every entry by the database, not summed from `data`.
    They are kept separate rather than netted because they answer different questions: `pending` is what
    no buyer has accepted yet, `released` is what the next weekly payout run will pay, `paid` is
    history.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceLedger
    """

    return sync_detailed(
        client=client,
        cursor=cursor,
        limit=limit,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[Error | MarketplaceLedger]:
    """What the seller is owed, and what is still being held.

     "Funds are held securely by Zinn® until the buyer accepts delivery" (docs/82 §1) is a promise to two
    people, and the seller is the one who needs to watch it — a balance they cannot see is
    indistinguishable from not being paid.

    The three balance figures are computed over every entry by the database, not summed from `data`.
    They are kept separate rather than netted because they answer different questions: `pending` is what
    no buyer has accepted yet, `released` is what the next weekly payout run will pay, `paid` is
    history.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceLedger]
    """

    kwargs = _get_kwargs(
        cursor=cursor,
        limit=limit,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Error | MarketplaceLedger | None:
    """What the seller is owed, and what is still being held.

     "Funds are held securely by Zinn® until the buyer accepts delivery" (docs/82 §1) is a promise to two
    people, and the seller is the one who needs to watch it — a balance they cannot see is
    indistinguishable from not being paid.

    The three balance figures are computed over every entry by the database, not summed from `data`.
    They are kept separate rather than netted because they answer different questions: `pending` is what
    no buyer has accepted yet, `released` is what the next weekly payout run will pay, `paid` is
    history.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceLedger
    """

    return (
        await asyncio_detailed(
            client=client,
            cursor=cursor,
            limit=limit,
        )
    ).parsed
