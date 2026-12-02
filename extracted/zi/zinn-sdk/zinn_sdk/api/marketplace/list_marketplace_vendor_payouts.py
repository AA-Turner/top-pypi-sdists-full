from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.marketplace_payout_list import MarketplacePayoutList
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
        "url": "/v1/marketplace/vendor/payouts",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MarketplacePayoutList | None:
    if response.status_code == 200:
        response_200 = MarketplacePayoutList.from_dict(response.json())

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
) -> Response[Error | MarketplacePayoutList]:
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
) -> Response[Error | MarketplacePayoutList]:
    """What has been paid out, and what is being held.

     ⭐ This is what makes a HELD payout something a seller can act on rather than money that silently did
    not arrive. docs/82 §7a is explicit that an unverified vendor is told exactly why and what to do,
    and a hold with no surface is the same as no hold at all from where they are standing — they simply
    were not paid.

    `hold_reason` is a NAMED code rather than prose, so a console can render an instruction per reason:
    "finish your verification" is a different action from "your balance is below this rail's minimum and
    is rolling over to next week".

    `external_ref` is empty for account credit, which never leaves the platform — a real distinction
    rather than a missing value.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplacePayoutList]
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
) -> Error | MarketplacePayoutList | None:
    """What has been paid out, and what is being held.

     ⭐ This is what makes a HELD payout something a seller can act on rather than money that silently did
    not arrive. docs/82 §7a is explicit that an unverified vendor is told exactly why and what to do,
    and a hold with no surface is the same as no hold at all from where they are standing — they simply
    were not paid.

    `hold_reason` is a NAMED code rather than prose, so a console can render an instruction per reason:
    "finish your verification" is a different action from "your balance is below this rail's minimum and
    is rolling over to next week".

    `external_ref` is empty for account credit, which never leaves the platform — a real distinction
    rather than a missing value.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplacePayoutList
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
) -> Response[Error | MarketplacePayoutList]:
    """What has been paid out, and what is being held.

     ⭐ This is what makes a HELD payout something a seller can act on rather than money that silently did
    not arrive. docs/82 §7a is explicit that an unverified vendor is told exactly why and what to do,
    and a hold with no surface is the same as no hold at all from where they are standing — they simply
    were not paid.

    `hold_reason` is a NAMED code rather than prose, so a console can render an instruction per reason:
    "finish your verification" is a different action from "your balance is below this rail's minimum and
    is rolling over to next week".

    `external_ref` is empty for account credit, which never leaves the platform — a real distinction
    rather than a missing value.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplacePayoutList]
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
) -> Error | MarketplacePayoutList | None:
    """What has been paid out, and what is being held.

     ⭐ This is what makes a HELD payout something a seller can act on rather than money that silently did
    not arrive. docs/82 §7a is explicit that an unverified vendor is told exactly why and what to do,
    and a hold with no surface is the same as no hold at all from where they are standing — they simply
    were not paid.

    `hold_reason` is a NAMED code rather than prose, so a console can render an instruction per reason:
    "finish your verification" is a different action from "your balance is below this rail's minimum and
    is rolling over to next week".

    `external_ref` is empty for account credit, which never leaves the platform — a real distinction
    rather than a missing value.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplacePayoutList
    """

    return (
        await asyncio_detailed(
            client=client,
            cursor=cursor,
            limit=limit,
        )
    ).parsed
